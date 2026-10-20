from datetime import date
from uuid import UUID

from asyncpg import Connection, Record
from fastapi import HTTPException

from app.repositories.meals import meal_attendance, meals, recipes
from app.services.food import require_active_membership

# Recipes

async def create_recipe(
    connection: Connection,
    *,
    household_id: UUID,
    user_id: UUID,
    name: str,
    instructions: str,
    servings: int,
    source_type: str
) -> Record:

    await require_active_membership(
        connection,
        household_id = household_id,
        user_id = user_id
    )

    return await recipes.create_recipe(
        connection,
        household_id = household_id,
        name = name,
        instructions = instructions,
        servings = servings,
        source_type = source_type
    )

async def get_recipes_by_household_id(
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

    return await recipes.get_recipes_by_household_id(
        connection,
        household_id
    )

async def get_recipe_by_id(
    connection: Connection,
    *,
    household_id: UUID,
    user_id: UUID,
    recipe_id: UUID
) -> Record:

    await require_active_membership(
        connection,
        household_id = household_id,
        user_id = user_id
    )

    record = await recipes.get_recipe_by_id(
        connection,
        household_id = household_id,
        recipe_id = recipe_id
    )

    if record is None:

        raise HTTPException(
            status_code = 404,
            detail = "Recipe not found"
        )

    return record

# Meals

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

# Meal attendance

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
