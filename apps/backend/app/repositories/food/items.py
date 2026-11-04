from uuid import UUID

from asyncpg import Connection, Record

# Create

async def create_food_item(
    connection: Connection,
    *,
    scope_household_id: UUID,
    name: str,
    category: str | None,
    default_unit: str
) -> Record:

    return await connection.fetchrow(
        """
        INSERT INTO food_items (scope_household_id, name, category, default_unit)
        VALUES ($1, $2, $3, $4)
        RETURNING *
        """,
        scope_household_id,
        name,
        category,
        default_unit
    )

# Read

async def get_food_item_by_id(
    connection: Connection,
    fooditem_id: UUID
) -> Record | None:

    return await connection.fetchrow(
        """
        SELECT *
        FROM food_items
        WHERE fooditem_id = $1
        """,
        fooditem_id
    )

# Prefer the household's own item over a common item with the same name
async def get_visible_food_item_by_name(
    connection: Connection,
    *,
    household_id: UUID,
    name: str
) -> Record | None:

    return await connection.fetchrow(
        """
        SELECT *
        FROM food_items
        WHERE (scope_household_id IS NULL OR scope_household_id = $1) AND lower(name) = lower($2)
        ORDER BY scope_household_id NULLS LAST
        LIMIT 1
        """,
        household_id,
        name
    )

async def get_visible_food_items_by_household_id(
    connection: Connection,
    household_id: UUID
) -> list[Record]:

    return await connection.fetch(
        """
        SELECT *
        FROM food_items
        WHERE scope_household_id IS NULL OR scope_household_id = $1
        ORDER BY name, fooditem_id
        """,
        household_id
    )
