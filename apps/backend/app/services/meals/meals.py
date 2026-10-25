from datetime import date
from uuid import UUID

from asyncpg import Connection, Record
from fastapi import HTTPException

from app.repositories.meals import meals, recipes
from app.services.households.permissions import require_active_membership

# Create

async def create_meal(
    connection: Connection,
    *,
    household_id: UUID,
    user_id: UUID,
    meal_date: date,
    meal_type: str,
    description: str,
    recipe_id: UUID | None = None,
    remarks: str | None = None
) -> Record:

    await require_active_membership(
        connection,
        household_id = household_id,
        user_id = user_id
    )

    if recipe_id is not None:

        recipe = await recipes.get_recipe_by_id(
            connection,
            household_id = household_id,
            recipe_id = recipe_id
        )

        if recipe is None:
            raise HTTPException(
                status_code = 404,
                detail = "Recipe not found"
            )

    return await meals.create_meal(
        connection,
        household_id = household_id,
        meal_date = meal_date,
        meal_type = meal_type,
        description = description,
        recipe_id = recipe_id,
        remarks = remarks
    )

# Read

async def get_meals_by_household_id(
    connection: Connection,
    *,
    household_id: UUID,
    user_id: UUID
) -> list[Record]:

    await require_active_membership(
        connection,
        household_id = household_id,
        user_id = user_id
    )

    return await meals.get_meals_by_household_id(
        connection,
        household_id
    )

async def get_meal_by_id(
    connection: Connection,
    *,
    household_id: UUID,
    user_id: UUID,
    meal_id: UUID
) -> Record:

    await require_active_membership(
        connection,
        household_id = household_id,
        user_id = user_id
    )

    record = await meals.get_meal_by_id(
        connection,
        household_id = household_id,
        meal_id = meal_id
    )

    if record is None:
        raise HTTPException(
            status_code = 404,
            detail = "Meal not found"
        )

    return record
