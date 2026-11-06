from decimal import Decimal
from uuid import UUID

from asyncpg import Connection, Record

ITEM_COLUMNS = """
    items.*,
    food.name,
    food.category
"""

ITEM_JOINS = """
    JOIN food_items AS food ON food.fooditem_id = items.fooditem_id
"""

# Create

async def create_shopping_item(
    connection: Connection,
    *,
    household_id: UUID,
    plan_id: UUID,
    fooditem_id: UUID,
    planned_quantity: Decimal | None,
    unit: str,
    status: str = "PLANNED",
    bought_quantity: Decimal | None = None,
    bought_unit: str | None = None,
    storage_id: UUID | None = None
) -> Record:

    return await connection.fetchrow(
        f"""
        WITH items AS (
            INSERT INTO shopping_items (household_id, plan_id, fooditem_id, planned_quantity, unit,
                status, bought_quantity, bought_unit, storage_id)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
            RETURNING *
        )
        SELECT {ITEM_COLUMNS}
        FROM items
        {ITEM_JOINS}
        """,
        household_id,
        plan_id,
        fooditem_id,
        planned_quantity,
        unit,
        status,
        bought_quantity,
        bought_unit,
        storage_id
    )

# Read

async def get_shopping_items_by_plan_id(
    connection: Connection,
    *,
    household_id: UUID,
    plan_id: UUID
) -> list[Record]:

    return await connection.fetch(
        f"""
        SELECT {ITEM_COLUMNS}
        FROM shopping_items AS items
        {ITEM_JOINS}
        WHERE items.household_id = $1 AND items.plan_id = $2
        ORDER BY items.planned_quantity IS NULL, items.created_at, items.shopping_item_id
        """,
        household_id,
        plan_id
    )

async def get_shopping_item_by_id(
    connection: Connection,
    *,
    household_id: UUID,
    plan_id: UUID,
    shopping_item_id: UUID
) -> Record | None:

    return await connection.fetchrow(
        f"""
        SELECT {ITEM_COLUMNS}
        FROM shopping_items AS items
        {ITEM_JOINS}
        WHERE items.household_id = $1 AND items.plan_id = $2 AND items.shopping_item_id = $3
        """,
        household_id,
        plan_id,
        shopping_item_id
    )

# Update

async def update_shopping_item(
    connection: Connection,
    *,
    household_id: UUID,
    shopping_item_id: UUID,
    planned_quantity: Decimal,
    unit: str
) -> Record | None:

    return await connection.fetchrow(
        f"""
        WITH items AS (
            UPDATE shopping_items
            SET planned_quantity = $3::numeric, unit = $4, updated_at = CURRENT_TIMESTAMP
            WHERE household_id = $1 AND shopping_item_id = $2 AND status = 'PLANNED'
            RETURNING *
        )
        SELECT {ITEM_COLUMNS}
        FROM items
        {ITEM_JOINS}
        """,
        household_id,
        shopping_item_id,
        planned_quantity,
        unit
    )

async def update_shopping_item_purchase(
    connection: Connection,
    *,
    household_id: UUID,
    shopping_item_id: UUID,
    status: str,
    bought_quantity: Decimal,
    bought_unit: str,
    storage_id: UUID | None
) -> Record | None:

    return await connection.fetchrow(
        """
        UPDATE shopping_items
        SET status = $3, bought_quantity = $4::numeric, bought_unit = $5, storage_id = $6,
            updated_at = CURRENT_TIMESTAMP
        WHERE household_id = $1 AND shopping_item_id = $2 AND status = 'PLANNED'
        RETURNING *
        """,
        household_id,
        shopping_item_id,
        status,
        bought_quantity,
        bought_unit,
        storage_id
    )

# Delete

async def delete_shopping_item(
    connection: Connection,
    *,
    household_id: UUID,
    shopping_item_id: UUID
) -> bool:

    result = await connection.execute(
        """
        DELETE FROM shopping_items
        WHERE household_id = $1 AND shopping_item_id = $2 AND status = 'PLANNED'
        """,
        household_id,
        shopping_item_id
    )

    return result == "DELETE 1"
