from typing import Annotated
from uuid import UUID

from asyncpg import Connection
from fastapi import APIRouter, Depends, status

from app.auth.backend import current_active_user
from app.db.dependencies import get_connection
from app.models.auth import User
from app.schemas.food.items import FoodItemCreate, FoodItemResponse
from app.services.food import items as food_item_service

router = APIRouter()

# Create

@router.post(
    "/items",
    response_model = FoodItemResponse,
    status_code = status.HTTP_201_CREATED
)
async def create_food_item(
    household_id: UUID,
    data: FoodItemCreate,
    connection: Annotated[Connection, Depends(get_connection)],
    user: Annotated[User, Depends(current_active_user)]
):

    record = await food_item_service.create_food_item(
        connection,
        household_id = household_id,
        user_id = user.user_id,
        name = data.name,
        category = data.category,
        default_unit = data.default_unit
    )

    return FoodItemResponse.model_validate(dict(record))

# Read

@router.get(
    "/items",
    response_model = list[FoodItemResponse]
)
async def get_visible_food_items_by_household_id(
    household_id: UUID,
    connection: Annotated[Connection, Depends(get_connection)],
    user: Annotated[User, Depends(current_active_user)]
):

    records = await food_item_service.get_visible_food_items_by_household_id(
        connection,
        household_id = household_id,
        user_id = user.user_id
    )

    return [
        FoodItemResponse.model_validate(dict(record))
        for record in records
    ]
