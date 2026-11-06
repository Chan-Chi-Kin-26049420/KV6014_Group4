from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.dependencies import CurrentUser, DatabaseConnection
from app.auth.backend import fastapi_users
from app.auth.dependencies import get_user_manager
from app.auth.manager import UserManager
from app.schemas.households.preferences import FoodPreferencesResponse, FoodPreferencesUpdate
from app.schemas.users import AccountUpdate, UserResponse
from app.services.auth import accounts
from app.services.households import preferences

router = APIRouter(
    prefix = "/users",
    tags = ["Users"]
)

# Read

@router.get("/me", response_model = UserResponse)
async def get_current_user(
    user: CurrentUser
) -> UserResponse:

    return UserResponse.model_validate(user)

# My food preferences and the households that can see them; empty until saved
@router.get("/me/food-preferences", response_model = FoodPreferencesResponse)
async def get_my_food_preferences(
    connection: DatabaseConnection,
    user: CurrentUser
):

    return await preferences.get_my_food_preferences(connection, user_id = user.user_id)

# Update

# Change my name, email or password
@router.patch("/me", response_model = UserResponse)
async def update_current_user(
    user_token: Annotated[tuple, Depends(fastapi_users.authenticator.current_user_token(active = True))],
    user_manager: Annotated[UserManager, Depends(get_user_manager)],
    data: AccountUpdate
) -> UserResponse:

    user, token = user_token
    updated = await accounts.update_my_account(user_manager, user = user, token = token, data = data)

    return UserResponse.model_validate(updated)

@router.put("/me/food-preferences", response_model = FoodPreferencesResponse)
async def update_my_food_preferences(
    connection: DatabaseConnection,
    user: CurrentUser,
    data: FoodPreferencesUpdate
):

    return await preferences.update_my_food_preferences(connection, user_id = user.user_id, data = data)
