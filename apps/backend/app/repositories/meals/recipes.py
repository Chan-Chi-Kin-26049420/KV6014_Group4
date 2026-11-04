from decimal import Decimal
from uuid import UUID

from asyncpg import Connection, Record

# Create

async def create_recipe(
    connection: Connection,
    *,
    household_id: UUID,
    name: str,
    instructions: str,
    servings: int,
    source_type: str
) -> Record:

    return await connection.fetchrow(
        """
        INSERT INTO recipes (household_id, name, instructions, servings, source_type)
        VALUES ($1, $2, $3, $4, $5)
        RETURNING *
        """,
        household_id,
        name,
        instructions,
        servings,
        source_type
    )

async def create_recipe_ingredient(
    connection: Connection,
    *,
    household_id: UUID,
    recipe_id: UUID,
    fooditem_id: UUID,
    quantity: Decimal,
    unit: str
) -> Record:

    return await connection.fetchrow(
        """
        INSERT INTO recipe_ingredients (household_id, recipe_id, fooditem_id, quantity, unit)
        VALUES ($1, $2, $3, $4, $5)
        RETURNING *
        """,
        household_id,
        recipe_id,
        fooditem_id,
        quantity,
        unit
    )

# Read

async def get_recipes_by_household_id(
    connection: Connection,
    household_id: UUID
) -> list[Record]:

    return await connection.fetch(
        """
        SELECT *
        FROM recipes
        WHERE household_id = $1
        ORDER BY name, recipe_id
        """,
        household_id
    )

async def get_recipe_by_id(
    connection: Connection,
    *,
    household_id: UUID,
    recipe_id: UUID
) -> Record | None:

    return await connection.fetchrow(
        """
        SELECT *
        FROM recipes
        WHERE household_id = $1 AND recipe_id = $2
        """,
        household_id,
        recipe_id
    )

async def get_recipe_ingredients(
    connection: Connection,
    *,
    household_id: UUID,
    recipe_id: UUID | None = None
) -> list[Record]:

    return await connection.fetch(
        """
        SELECT ingredients.*, items.name
        FROM recipe_ingredients AS ingredients
        JOIN food_items AS items ON items.fooditem_id = ingredients.fooditem_id
        WHERE ingredients.household_id = $1 AND ($2::uuid IS NULL OR ingredients.recipe_id = $2)
        ORDER BY ingredients.recipe_id, ingredients.created_at, ingredients.ingredient_id
        """,
        household_id,
        recipe_id
    )
