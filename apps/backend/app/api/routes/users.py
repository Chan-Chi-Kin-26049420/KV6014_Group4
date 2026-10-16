from typing import Annotated

from fastapi import APIRouter, Depends

from app.auth.backend import current_active_user
from app.models.auth import User
from app.schemas.users import UserResponse

router = APIRouter(
    prefix = "/users",
    tags = ["Users"]
)

@router.get("/me", response_model = UserResponse)
async def get_current_user(
    user: Annotated[User, Depends(current_active_user)]
) -> UserResponse:

    return UserResponse.model_validate(user)