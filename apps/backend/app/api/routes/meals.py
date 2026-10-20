from typing import Annotated
from uuid import UUID

from asyncpg import Connection
from fastapi import APIRouter, Depends, status

from app.auth.backend import current_active_user
from app.db.dependencies import get_connection
from app.models.auth import User
from app.schemas.food import FoodAllocationCreate, FoodAllocationResponse
from app.schemas.meal import (
    MealCreate,
    MealResponse,
    MealAttendanceUpdate,
    MealAttendanceResponse
)
from app.services import food as food_service
from app.services import meals as meal_service

router = APIRouter(
    prefix = "/households/{household_id}/meals",
    tags = ["Meals"]
)

# Meals

@router.post(
    "",
    response_model = MealResponse,
    status_code = status.HTTP_201_CREATED
)
async def create_meal(
    household_id: UUID,
    data: MealCreate,
    connection: Annotated[Connection, Depends(get_connection)],
    user: Annotated[User, Depends(current_active_user)]
):

    record = await meal_service.create_meal(
        connection,
        household_id = household_id,
        user_id = user.user_id,
        meal_date = data.meal_date,
        meal_type = data.meal_type,
        description = data.description,
        recipe_id = data.recipe_id,
        remarks = data.remarks
    )

    return MealResponse.model_validate(dict(record))

@router.get(
    "",
    response_model = list[MealResponse]
)
async def get_meals_by_household_id(
    household_id: UUID,
    connection: Annotated[Connection, Depends(get_connection)],
    user: Annotated[User, Depends(current_active_user)]
):

    records = await meal_service.get_meals_by_household_id(
        connection,
        household_id = household_id,
        user_id = user.user_id
    )

    return [
        MealResponse.model_validate(dict(record))
        for record in records
    ]

@router.get(
    "/{meal_id}",
    response_model = MealResponse
)
async def get_meal_by_id(
    household_id: UUID,
    meal_id: UUID,
    connection: Annotated[Connection, Depends(get_connection)],
    user: Annotated[User, Depends(current_active_user)]
):

    record = await meal_service.get_meal_by_id(
        connection,
        household_id = household_id,
        user_id = user.user_id,
        meal_id = meal_id
    )

    return MealResponse.model_validate(dict(record))

# Food allocations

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
    
# Meal attendance

@router.put(
    "/{meal_id}/attendance/me",
    response_model = MealAttendanceResponse
)
async def update_my_meal_attendance(
    household_id: UUID,
    meal_id: UUID,
    data: MealAttendanceUpdate,
    connection: Annotated[Connection, Depends(get_connection)],
    user: Annotated[User, Depends(current_active_user)]
):

    record = await meal_service.update_my_meal_attendance(
        connection,
        household_id = household_id,
        user_id = user.user_id,
        meal_id = meal_id,
        attendance_status = data.attendance_status
    )

    return MealAttendanceResponse.model_validate(dict(record))

@router.get(
    "/{meal_id}/attendance/me",
    response_model = MealAttendanceResponse | None
)
async def get_my_meal_attendance(
    household_id: UUID,
    meal_id: UUID,
    connection: Annotated[Connection, Depends(get_connection)],
    user: Annotated[User, Depends(current_active_user)]
):

    record = await meal_service.get_my_meal_attendance(
        connection,
        household_id = household_id,
        user_id = user.user_id,
        meal_id = meal_id
    )

    if record is None:
        return None

    return MealAttendanceResponse.model_validate(dict(record))

@router.get(
    "/{meal_id}/attendance",
    response_model = list[MealAttendanceResponse]
)
async def get_meal_attendance_by_meal_id(
    household_id: UUID,
    meal_id: UUID,
    connection: Annotated[Connection, Depends(get_connection)],
    user: Annotated[User, Depends(current_active_user)]
):

    records = await meal_service.get_meal_attendance_by_meal_id(
        connection,
        household_id = household_id,
        user_id = user.user_id,
        meal_id = meal_id
    )

    return [
        MealAttendanceResponse.model_validate(dict(record))
        for record in records
    ]
