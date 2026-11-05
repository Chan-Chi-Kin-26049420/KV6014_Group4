from fastapi import APIRouter

from app.api.dependencies import CurrentUser, DatabaseConnection
from app.schemas.households.preferences import FoodPreferencesResponse, FoodPreferencesUpdate
from app.schemas.users import UserResponse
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

@router.put("/me/food-preferences", response_model = FoodPreferencesResponse)
async def update_my_food_preferences(
    connection: DatabaseConnection,
    user: CurrentUser,
    data: FoodPreferencesUpdate
):

    return await preferences.update_my_food_preferences(connection, user_id = user.user_id, data = data)
