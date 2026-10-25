from typing import Annotated
from uuid import UUID

from asyncpg import Connection
from fastapi import APIRouter, Depends, status

from app.auth.backend import current_active_user
from app.db.dependencies import get_connection
from app.models.auth import User
from app.schemas.meals.meals import MealCreate, MealResponse
from app.services.meals import meals as meal_service

router = APIRouter()

# Create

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

# Read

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
