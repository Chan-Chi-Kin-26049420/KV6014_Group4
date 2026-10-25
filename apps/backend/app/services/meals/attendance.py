from uuid import UUID

from asyncpg import Connection, Record
from fastapi import HTTPException

from app.repositories.meals import (
    attendance as meal_attendance,
    meals,
)
from app.services.households.permissions import require_active_membership

# Read

async def get_my_meal_attendance(
    connection: Connection,
    *,
    household_id: UUID,
    user_id: UUID,
    meal_id: UUID
) -> Record | None:

    await require_active_membership(
        connection,
        household_id = household_id,
        user_id = user_id
    )

    meal = await meals.get_meal_by_id(
        connection,
        household_id = household_id,
        meal_id = meal_id
    )

    if meal is None:
        raise HTTPException(
            status_code = 404,
            detail = "Meal not found"
        )

    return await meal_attendance.get_meal_attendance_by_user_id(
        connection,
        household_id = household_id,
        meal_id = meal_id,
        user_id = user_id
    )

async def get_meal_attendance_by_meal_id(
    connection: Connection,
    *,
    household_id: UUID,
    user_id: UUID,
    meal_id: UUID
) -> list[Record]:

    await require_active_membership(
        connection,
        household_id = household_id,
        user_id = user_id
    )

    meal = await meals.get_meal_by_id(
        connection,
        household_id = household_id,
        meal_id = meal_id
    )

    if meal is None:
        raise HTTPException(
            status_code = 404,
            detail = "Meal not found"
        )

    return await meal_attendance.get_meal_attendance_by_meal_id(
        connection,
        household_id = household_id,
        meal_id = meal_id
    )

# Update

async def update_my_meal_attendance(
    connection: Connection,
    *,
    household_id: UUID,
    user_id: UUID,
    meal_id: UUID,
    attendance_status: str
) -> Record:

    async with connection.transaction():

        await require_active_membership(
            connection,
            household_id = household_id,
            user_id = user_id
        )

        meal = await meals.get_meal_by_id_for_update(
            connection,
            household_id = household_id,
            meal_id = meal_id
        )

        if meal is None:
            raise HTTPException(
                status_code = 404,
                detail = "Meal not found"
            )

        if meal["status"] != "PLANNED":
            raise HTTPException(
                status_code = 409,
                detail = "Attendance can only be updated for a planned meal"
            )

        return await meal_attendance.upsert_meal_attendance(
            connection,
            household_id = household_id,
            meal_id = meal_id,
            user_id = user_id,
            attendance_status = attendance_status
        )
