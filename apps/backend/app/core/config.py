from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    
    model_config = SettingsConfigDict(
        secrets_dir = "/run/secrets",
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