from typing import Self

from pydantic import BaseModel, ConfigDict, Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

class QwenModel(BaseModel):

    model_config = ConfigDict(extra = "forbid", str_strip_whitespace = True)

    name: str = Field(min_length = 1)
    context_window: int = Field(gt = 0)
    max_output: int = Field(gt = 0)
    default_output: int = Field(gt = 0)
    timeout: float = Field(gt = 0, allow_inf_nan = False)

    @model_validator(mode = "after")
    def validate_output_limit(self) -> Self:

        if self.max_output >= self.context_window:
            raise ValueError("Model output limit must leave space for input")

        if self.default_output > self.max_output:
            raise ValueError("Default output must not exceed the model output limit")

        return self

class Settings(BaseSettings):
    
    model_config = SettingsConfigDict(
        secrets_dir = "/run/secrets",
    )

    web_origins: list[str] = Field(
        validation_alias = "FOODPLAN_WEB_ORIGINS",
        min_length = 1
    )
    
    postgres_host: str = Field(
        validation_alias = "POSTGRES_HOST",
        min_length = 1
    )
    
    postgres_port: int = Field(
        validation_alias = "POSTGRES_PORT",
        ge = 1,
        le = 65535
    )
    
    postgres_db: str = Field(
        validation_alias = "POSTGRES_DB",
        min_length = 1
    )
    
    postgres_user: str = Field(
        validation_alias = "POSTGRES_USER",
        min_length = 1
    )
    
    postgres_password: SecretStr = Field(
        validation_alias = "POSTGRES_PASSWORD",
        min_length = 1
    )
    
    session_lifetime_seconds: int = Field(
        validation_alias = "SESSION_LIFETIME_SECONDS",
        ge = 1
    )

    # Qwen

    qwen_api_key: SecretStr = Field(
        validation_alias = "QWEN_API_KEY",
        repr = False
    )

    qwen_base_url: str = Field(
        validation_alias = "QWEN_BASE_URL",
        min_length = 1
    )

    qwen_thinking: bool = Field(
        validation_alias = "QWEN_THINKING"
    )

    qwen_thinking_budget: int = Field(
        validation_alias = "QWEN_THINKING_BUDGET",
        gt = 0
    )

    qwen_max_requests: int = Field(
        validation_alias = "QWEN_MAX_REQUESTS",
        gt = 0
    )

    qwen_models: list[QwenModel] = Field(
        validation_alias = "QWEN_MODELS",
        min_length = 1
    )

    qwen_default_model: str = Field(
        validation_alias = "QWEN_DEFAULT_MODEL",
        min_length = 1
    )

    qwen_thinking_model: str = Field(
        validation_alias = "QWEN_THINKING_MODEL",
        min_length = 1
    )

    # GitHub sign-in is hidden in the app until all three are set

    github_client_id: str = Field(
        default = "",
        validation_alias = "GITHUB_CLIENT_ID"
    )

    github_client_secret: SecretStr = Field(
        default = SecretStr(""),
        validation_alias = "GITHUB_CLIENT_SECRET",
        repr = False
    )

    # The address of /auth/github/callback the phone's browser reaches, as entered in the GitHub OAuth app
    github_redirect_url: str = Field(
        default = "",
        validation_alias = "GITHUB_REDIRECT_URL"
    )

    @property
    def github_sign_in_enabled(self) -> bool:

        return bool(self.github_client_id and self.github_client_secret.get_secret_value().strip() and self.github_redirect_url)

    @model_validator(mode = "after")
    def validate_qwen_models(self) -> Self:

        names = [model.name for model in self.qwen_models]

        if len(names) != len(set(names)):
            raise ValueError("Qwen model names must be unique")

        if self.qwen_default_model not in names:
            raise ValueError("Qwen default model must exist in QWEN_MODELS")

        if self.qwen_thinking_model not in names:
            raise ValueError("Qwen thinking model must exist in QWEN_MODELS")

        if self.qwen_thinking:

            model = next(model for model in self.qwen_models if model.name == self.qwen_thinking_model)

            if self.qwen_thinking_budget >= model.default_output:
                raise ValueError("Thinking budget must leave space for the answer")

        return self
