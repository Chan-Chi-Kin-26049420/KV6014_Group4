from datetime import datetime
from typing import Annotated, Self
from uuid import UUID

from fastapi_users import schemas

from pydantic import (
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator
)

DisplayName = Annotated[
    str,
    StringConstraints(
        strip_whitespace = True,
        min_length = 1,
        max_length = 100
    )
]

class UserResponse(schemas.BaseUser[UUID]):
    """ Response: User information """

    id: UUID = Field(serialization_alias = "user_id")
    display_name: str
    created_at: datetime
    updated_at: datetime

class UserUpdate(schemas.BaseUserUpdate):
    """ Request: Update user information """

    model_config = ConfigDict(extra = "forbid")

    display_name: DisplayName | None = None
    password: str | None = Field(default = None, repr = False)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str | None) -> str | None:
        
        if value is None:
            return None

        return value.lower()

    # Validate after all field validation has completed
    @model_validator(mode = "after")
    def validate_update(self) -> Self:
        
        if not self.model_fields_set:
            raise ValueError("No fields provided for update")

        for field in self.model_fields_set:
            if getattr(self, field) is None:
                raise ValueError("Update fields cannot be null")

        return self