from datetime import date
from uuid import UUID

from asyncpg import Record
from fastapi import HTTPException

from app.repositories.meals import meals, recipes
from app.services.households.access import HouseholdAccess

# Create

async def create_meal(
    household: HouseholdAccess,
    *,
    meal_date: date,
    meal_type: str,
    description: str,
    recipe_id: UUID | None = None,
    remarks: str | None = None
) -> Record:

    if recipe_id is not None:

        recipe = await recipes.get_recipe_by_id(
            household.connection,
            household_id = household.household_id,
            recipe_id = recipe_id
        )

        if recipe is None:
            raise HTTPException(
                status_code = 404,
                detail = "Recipe not found"
            )

    return await meals.create_meal(
        household.connection,
        household_id = household.household_id,
        meal_date = meal_date,
        meal_type = meal_type,
        description = description,
        recipe_id = recipe_id,
        remarks = remarks
    )

# Read

def is_upcoming_meal(record, local_date: date) -> bool:

    return record["status"] == "PLANNED" and record["meal_date"] >= local_date

async def get_meals_by_household_id(
    household: HouseholdAccess,
) -> list[Record]:

    return await meals.get_meals_by_household_id(
        household.connection,
        household.household_id
    )

async def get_meal_by_id(
    household: HouseholdAccess,
    *,
    meal_id: UUID
) -> Record:

    record = await meals.get_meal_by_id(
        household.connection,
        household_id = household.household_id,
        meal_id = meal_id
    )

    if record is None:
        raise HTTPException(
            status_code = 404,
            detail = "Meal not found"
        )

    return record
