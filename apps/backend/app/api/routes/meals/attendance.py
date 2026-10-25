from typing import Annotated
from uuid import UUID

from asyncpg import Connection
from fastapi import APIRouter, Depends

from app.auth.backend import current_active_user
from app.db.dependencies import get_connection
from app.models.auth import User
from app.schemas.meals.attendance import MealAttendanceUpdate, MealAttendanceResponse
from app.services.meals import attendance as attendance_service

router = APIRouter()

# Read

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

    record = await attendance_service.get_my_meal_attendance(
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

    records = await attendance_service.get_meal_attendance_by_meal_id(
        connection,
        household_id = household_id,
        user_id = user.user_id,
        meal_id = meal_id
    )

    return [
        MealAttendanceResponse.model_validate(dict(record))
        for record in records
    ]

# Update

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

    record = await attendance_service.update_my_meal_attendance(
        connection,
        household_id = household_id,
        user_id = user.user_id,
        meal_id = meal_id,
        attendance_status = data.attendance_status
    )

    return MealAttendanceResponse.model_validate(dict(record))
