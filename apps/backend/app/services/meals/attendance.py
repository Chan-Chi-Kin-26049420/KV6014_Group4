from datetime import date
from uuid import UUID

from asyncpg import Record
from fastapi import HTTPException

from app.repositories.meals import (
    attendance as meal_attendance,
    meals,
)
from app.services.households.access import HouseholdAccess

# Read

def validate_meal_attendance(
    meal,
    *,
    local_date: date | None = None
) -> None:

    if meal["status"] != "PLANNED":
        raise HTTPException(
            status_code = 409,
            detail = "Attendance can only be updated for a planned meal"
        )

    if local_date is not None and meal["meal_date"] < local_date:
        raise HTTPException(
            status_code = 409,
            detail = "The meal is no longer in the upcoming plan. Please submit your update again."
        )

async def get_my_meal_attendance(
    household: HouseholdAccess,
    *,
    meal_id: UUID
) -> Record | None:

    meal = await meals.get_meal_by_id(
        household.connection,
        household_id = household.household_id,
        meal_id = meal_id
    )

    if meal is None:
        raise HTTPException(
            status_code = 404,
            detail = "Meal not found"
        )

    return await meal_attendance.get_meal_attendance_by_user_id(
        household.connection,
        household_id = household.household_id,
        meal_id = meal_id,
        user_id = household.user_id
    )

async def get_meal_attendance_by_meal_id(
    household: HouseholdAccess,
    *,
    meal_id: UUID
) -> list[Record]:

    meal = await meals.get_meal_by_id(
        household.connection,
        household_id = household.household_id,
        meal_id = meal_id
    )

    if meal is None:
        raise HTTPException(
            status_code = 404,
            detail = "Meal not found"
        )

    return await meal_attendance.get_meal_attendance_by_meal_id(
        household.connection,
        household_id = household.household_id,
        meal_id = meal_id
    )

# Update

async def update_my_meal_attendance(
    household: HouseholdAccess,
    *,
    meal_id: UUID,
    attendance_status: str
) -> Record:

    async with household.connection.transaction():

        meal = await meals.get_meal_by_id_for_update(
            household.connection,
            household_id = household.household_id,
            meal_id = meal_id
        )

        if meal is None:
            raise HTTPException(
                status_code = 404,
                detail = "Meal not found"
            )

        validate_meal_attendance(meal)

        return await meal_attendance.upsert_meal_attendance(
            household.connection,
            household_id = household.household_id,
            meal_id = meal_id,
            user_id = household.user_id,
            attendance_status = attendance_status
        )
