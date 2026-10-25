from fastapi import APIRouter

from app.api.dependencies import CurrentUser
from app.schemas.users import UserResponse

router = APIRouter(
    prefix = "/users",
    tags = ["Users"]
)

@router.get("/me", response_model = UserResponse)
async def get_current_user(
    user: CurrentUser
) -> UserResponse:

    return UserResponse.model_validate(user)