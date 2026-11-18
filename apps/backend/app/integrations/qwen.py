from asyncio import Semaphore, timeout
from json import JSONDecodeError, loads
from typing import Any

from openai import APIError, AsyncOpenAI

from app.core.config import QwenModel, Settings

class QwenError(Exception):
    """ Raised when Qwen cannot complete a request """

class QwenClient:

    def __init__(self, settings: Settings):

        self.settings = settings
        self.models = {model.name: model for model in settings.qwen_models}
        self.request_limit = Semaphore(settings.qwen_max_requests)
        self.admission_limit = Semaphore(settings.qwen_max_requests)
        self.client = None

        # An empty secret file allows setup before an API key has been supplied
        api_key = settings.qwen_api_key.get_secret_value().strip()

        if api_key:

            self.client = AsyncOpenAI(
                api_key = api_key,
                base_url = settings.qwen_base_url,
                timeout = self.get_model().timeout,
                max_retries = 0
            )

    # Create

    async def create_json_response(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        model_name: str | None = None
    ) -> dict[str, Any]:

        if self.client is None:
            raise QwenError("Qwen is not configured. Add the API key to the backend secret file.")

        model = self.get_model(model_name)
        extra_body = {"enable_thinking": self.settings.qwen_thinking}

        if self.settings.qwen_thinking:

            if self.settings.qwen_thinking_budget >= model.default_output:
                raise QwenError("The thinking budget must leave space for the answer.")

            extra_body["thinking_budget"] = self.settings.qwen_thinking_budget

        # The service supplies the task, expected fields and an example JSON response
        messages = [
            {
                "role": "system",
                "content": f"{system_prompt}\nReturn one JSON object without markdown."
            },
            {
                "role": "user",
                "content": user_prompt
            }
        ]

        # Limit simultaneous requests and include queue time in the model timeout
        try:

            async with timeout(model.timeout):

                async with self.request_limit:

                    response = await self.client.chat.completions.create(
                        model = model.name,
                        messages = messages,
                        response_format = {"type": "json_object"},
                        max_completion_tokens = model.default_output,
                        timeout = model.timeout,
                        extra_body = extra_body
                    )

        except (APIError, TimeoutError) as error:

            raise QwenError("Qwen could not complete the request. Please try again.") from error

        # Reject empty or interrupted responses instead of using partial output
        if not response.choices:
            raise QwenError("Qwen returned no response.")

        # Get the response returned
        choice = response.choices[0]
        content = choice.message.content

        if choice.finish_reason != "stop" or choice.message.refusal:
            raise QwenError("Qwen did not return a complete response.")

        if not content or not content.strip():
            raise QwenError("Qwen returned an empty response.")

        try:

            result = loads(content)

        except JSONDecodeError as error:

            raise QwenError("Qwen returned invalid JSON.") from error

        if not isinstance(result, dict):
            raise QwenError("Qwen must return a JSON object.")

        return result

    # Read

    def get_model(self, model_name: str | None = None) -> QwenModel:

        if model_name is None:

            if self.settings.qwen_thinking:
                model_name = self.settings.qwen_thinking_model
            else:
                model_name = self.settings.qwen_default_model

        model = self.models.get(model_name)

        if model is None:
            raise QwenError("The requested Qwen model is not configured.")

        return model

    # Close

    async def close(self) -> None:

        if self.client is not None:
            await self.client.close()
