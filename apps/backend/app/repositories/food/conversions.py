from decimal import Decimal
from uuid import UUID

from asyncpg import Connection, Record

# Create

async def create_food_conversion(
    connection: Connection,
    *,
    household_id: UUID,
    storage_id: UUID,
    source_storage_id: UUID,
    quantity: Decimal,
    unit: str
) -> Record:

    return await connection.fetchrow(
        """
        INSERT INTO food_conversions (household_id, storage_id, source_storage_id, quantity, unit)
        VALUES ($1, $2, $3, $4, $5)
        RETURNING *
        """,
        household_id,
        storage_id,
        source_storage_id,
        quantity,
        unit
    )

# Read

# What a food was made from, and what it was used to make, with the other food's name
async def get_food_conversions_by_storage_id(
    connection: Connection,
    *,
    household_id: UUID,
    storage_id: UUID
) -> list[Record]:

    return await connection.fetch(
        """
        SELECT conversions.storage_id, conversions.source_storage_id, conversions.quantity,
            conversions.unit, conversions.created_at,
            made.name AS made_name, source.name AS source_name
        FROM food_conversions AS conversions
        JOIN food_storage AS made_storage ON made_storage.storage_id = conversions.storage_id
        JOIN food_items AS made ON made.fooditem_id = made_storage.fooditem_id
        JOIN food_storage AS source_storage ON source_storage.storage_id = conversions.source_storage_id
        JOIN food_items AS source ON source.fooditem_id = source_storage.fooditem_id
        WHERE conversions.household_id = $1
            AND (conversions.storage_id = $2 OR conversions.source_storage_id = $2)
        ORDER BY conversions.created_at, source.name
        """,
        household_id,
        storage_id
    )

# Delete

# Undoing a conversion removes the made food entirely: its links, its history and the record
async def delete_converted_food_storage(
    connection: Connection,
    *,
    household_id: UUID,
    storage_id: UUID
) -> None:

    await connection.execute(
        "DELETE FROM food_conversions WHERE household_id = $1 AND storage_id = $2",
        household_id,
        storage_id
    )
    await connection.execute(
        "DELETE FROM food_history WHERE household_id = $1 AND storage_id = $2",
        household_id,
        storage_id
    )
    await connection.execute(
        "DELETE FROM food_storage WHERE household_id = $1 AND storage_id = $2",
        household_id,
        storage_id
    )
