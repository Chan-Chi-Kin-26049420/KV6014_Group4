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
