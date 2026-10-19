from decimal import Decimal
from uuid import UUID

from asyncpg import Connection, Record

async def create_food_storage(
    connection: Connection,
    *,
    household_id: UUID,
    fooditem_id: UUID,
    current_quantity: Decimal,
    unit: str,
    is_opened: bool = False,
    food_state: str = "RAW",
    is_leftover: bool = False,
    storage_location: str | None = None
) -> Record:

    return await connection.fetchrow(
        """
        INSERT INTO food_storage (household_id, fooditem_id, current_quantity, unit,
            is_opened, food_state, is_leftover, storage_location)
        VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
        RETURNING *
        """,
        household_id,
        fooditem_id,
        current_quantity,
        unit,
        is_opened,
        food_state,
        is_leftover,
        storage_location
    )

async def get_food_storage_by_id(
    connection: Connection,
    *,
    household_id: UUID,
    storage_id: UUID
) -> Record | None:

    return await connection.fetchrow(
        """
        SELECT *
        FROM food_storage
        WHERE household_id = $1 AND storage_id = $2
        """,
        household_id,
        storage_id
    )

async def get_available_food_storage_by_household_id(
    connection: Connection,
    household_id: UUID
) -> list[Record]:

    return await connection.fetch(
        """
        SELECT *
        FROM food_storage
        WHERE household_id = $1 AND status = 'AVAILABLE' AND current_quantity > 0
        ORDER BY created_at, storage_id
        """,
        household_id
    )
