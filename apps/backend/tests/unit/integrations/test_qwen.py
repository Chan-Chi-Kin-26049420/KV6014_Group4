import asyncio
from unittest.mock import Mock

import pytest
from openai import APIError

from app.integrations.qwen import QwenError

# Create

@pytest.mark.parametrize("content", [None, "", "   ", "not json", "[]", "null"])
def test_create_json_response_rejects_invalid_content(qwen_client, content):
    """
    Test
    1. Empty, malformed and non-object output cannot become suggested changes
    """

    qwen_client.client.chat.completions.create.return_value.choices[0].message.content = content

    with pytest.raises(QwenError):
        asyncio.run(qwen_client.create_json_response(system_prompt = "Return JSON", user_prompt = "Food"))

def test_create_json_response_provider_failure(qwen_client):
    """
    Test
    1. Provider details are not included in the public error message
    2. Failure releases the request slot so another request can succeed
    """

    qwen_client.client.chat.completions.create.side_effect = APIError(
        "private-provider-details",
        request = Mock(),
        body = None
    )

    with pytest.raises(QwenError) as error:
        asyncio.run(qwen_client.create_json_response(system_prompt = "Return JSON", user_prompt = "Food"))

    assert "private-provider-details" not in str(error.value)
    qwen_client.client.chat.completions.create.side_effect = None
    result = asyncio.run(qwen_client.create_json_response(system_prompt = "Return JSON", user_prompt = "Food"))
    assert result == {"changes": []}

# Edge cases

def test_create_json_response(qwen_client):
    """
    Test
    1. A valid JSON response is parsed into a dictionary
    """

    result = asyncio.run(qwen_client.create_json_response(
        system_prompt = "Return JSON",
        user_prompt = "Food"
    ))

    assert result == {"changes": []}

@pytest.mark.parametrize("finish_reason, refusal", [("length", None), ("stop", "Refused")])
def test_create_json_response_rejects_incomplete_output(qwen_client, finish_reason, refusal):
    """
    Test
    1. Truncated or refused output is rejected even if the content is valid JSON
    """

    choice = qwen_client.client.chat.completions.create.return_value.choices[0]
    choice.finish_reason = finish_reason
    choice.message.refusal = refusal

    with pytest.raises(QwenError, match = "complete response"):
        asyncio.run(qwen_client.create_json_response(system_prompt = "Return JSON", user_prompt = "Food"))

def test_create_json_response_empty_choices(qwen_client):
    """
    Test
    1. A response without choices is rejected
    """

    qwen_client.client.chat.completions.create.return_value.choices = []

    with pytest.raises(QwenError, match = "no response"):
        asyncio.run(qwen_client.create_json_response(system_prompt = "Return JSON", user_prompt = "Food"))

def test_create_json_response_timeout(qwen_client):
    """
    Test
    1. The model timeout also bounds a provider request that does not complete
    """

    qwen_client.models["qwen3.8-flash"].timeout = 0.01

    async def wait_for_response(**kwargs):

        await asyncio.Event().wait()

    qwen_client.client.chat.completions.create.side_effect = wait_for_response

    with pytest.raises(QwenError):
        asyncio.run(qwen_client.create_json_response(system_prompt = "Return JSON", user_prompt = "Food"))
