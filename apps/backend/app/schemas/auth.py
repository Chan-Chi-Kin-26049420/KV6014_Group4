from fastapi_users import schemas

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator
)

from app.schemas.users import DisplayName

class RegisterRequest(schemas.BaseUserCreate):
    """ Request: Register new user using email and password """
    
    model_config = ConfigDict(extra = "forbid")

    display_name: DisplayName
    password: str = Field(
        min_length = 8,
        max_length = 128,
        repr = False
    )
    
    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        
        return value.lower()

class GitHubSessionCreate(BaseModel):
    """ Request: The one-time code the browser brought back to the app """

    model_config = ConfigDict(extra = "forbid")

    code: str = Field(min_length = 1, max_length = 200, repr = False)

class AuthProviders(BaseModel):
    """ Response: Other ways to sign in that are set up """

    github: bool
