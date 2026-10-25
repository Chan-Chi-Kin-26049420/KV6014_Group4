from uuid import UUID

from asyncpg import Connection, Record
from fastapi import HTTPException

from app.repositories.meals import recipes
from app.services.households.permissions import require_active_membership

# Create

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
    
# Read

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
