from typing import Annotated
from uuid import UUID

from asyncpg import Connection
from fastapi import APIRouter, Depends, status

from app.auth.backend import current_active_user
from app.db.dependencies import get_connection
from app.models.auth import User
from app.schemas.food.allocations import FoodAllocationCreate, FoodAllocationResponse
from app.services.food import allocations as food_service

router = APIRouter()

# Create

@router.post(
    "/{meal_id}/allocations",
    response_model = FoodAllocationResponse,
    status_code = status.HTTP_201_CREATED
)
async def create_food_allocation(
    household_id: UUID,
    meal_id: UUID,
    data: FoodAllocationCreate,
    connection: Annotated[Connection, Depends(get_connection)],
    user: Annotated[User, Depends(current_active_user)]
):

    record = await food_service.create_food_allocation(
        connection,
        household_id = household_id,
        user_id = user.user_id,
        meal_id = meal_id,
        storage_id = data.storage_id,
        allocated_quantity = data.allocated_quantity
    )

    return FoodAllocationResponse.model_validate(dict(record))

# Read

@router.get(
    "/{meal_id}/allocations",
    response_model = list[FoodAllocationResponse]
)
async def get_active_food_allocations_by_meal_id(
    household_id: UUID,
    meal_id: UUID,
    connection: Annotated[Connection, Depends(get_connection)],
    user: Annotated[User, Depends(current_active_user)]
):

    records = await food_service.get_active_food_allocations_by_meal_id(
        connection,
        household_id = household_id,
        user_id = user.user_id,
        meal_id = meal_id
    )

    return [
        FoodAllocationResponse.model_validate(dict(record))
        for record in records
    ]
