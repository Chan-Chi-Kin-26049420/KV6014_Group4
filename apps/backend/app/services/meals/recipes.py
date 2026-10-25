from uuid import UUID

from asyncpg import Record
from fastapi import HTTPException

from app.repositories.meals import recipes
from app.services.households.access import HouseholdAccess

# Create

async def create_recipe(
    household: HouseholdAccess,
    *,
    name: str,
    instructions: str,
    servings: int,
    source_type: str
) -> Record:

    return await recipes.create_recipe(
        household.connection,
        household_id = household.household_id,
        name = name,
        instructions = instructions,
        servings = servings,
        source_type = source_type
    )
    
# Read

async def get_recipes_by_household_id(
    household: HouseholdAccess,
) -> list[Record]:

    return await recipes.get_recipes_by_household_id(
        household.connection,
        household.household_id
    )

async def get_recipe_by_id(
    household: HouseholdAccess,
    *,
    recipe_id: UUID
) -> Record:

    record = await recipes.get_recipe_by_id(
        household.connection,
        household_id = household.household_id,
        recipe_id = recipe_id
    )

    if record is None:
        raise HTTPException(
            status_code = 404,
            detail = "Recipe not found"
        )

    return record
