from uuid import UUID

from asyncpg import Record
from fastapi import HTTPException

from app.repositories.meals import recipes
from app.services.food import items as food_items
from app.services.households.access import HouseholdAccess

# Create

# Ingredients are optional; a food the household does not know yet is added as its own item
async def create_recipe(
    household: HouseholdAccess,
    *,
    name: str,
    instructions: str,
    servings: int,
    source_type: str,
    ingredients: list[dict] | None = None
) -> Record:

    async with household.connection.transaction():

        record = await recipes.create_recipe(
            household.connection,
            household_id = household.household_id,
            name = name,
            instructions = instructions,
            servings = servings,
            source_type = source_type
        )

        for ingredient in ingredients or []:

            item = await food_items.get_or_create_food_item(
                household,
                name = ingredient["name"],
                category = ingredient.get("category"),
                default_unit = ingredient["unit"]
            )

            await recipes.create_recipe_ingredient(
                household.connection,
                household_id = household.household_id,
                recipe_id = record["recipe_id"],
                fooditem_id = item["fooditem_id"],
                quantity = ingredient["quantity"],
                unit = ingredient["unit"]
            )

        return record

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

async def get_recipe_ingredients(
    household: HouseholdAccess,
    *,
    recipe_id: UUID | None = None
) -> list[Record]:

    return await recipes.get_recipe_ingredients(
        household.connection,
        household_id = household.household_id,
        recipe_id = recipe_id
    )
