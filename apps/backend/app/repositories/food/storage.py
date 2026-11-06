from datetime import datetime
from decimal import Decimal
from uuid import UUID

from asyncpg import Connection, Record

# Create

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
    storage_location: str | None = None,
    is_converted: bool = False
) -> Record:

    return await connection.fetchrow(
        """
        INSERT INTO food_storage (household_id, fooditem_id, current_quantity, unit,
            is_opened, food_state, is_leftover, storage_location, is_converted)
        VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
        RETURNING *
        """,
        household_id,
        fooditem_id,
        current_quantity,
        unit,
        is_opened,
        food_state,
        is_leftover,
        storage_location,
        is_converted
    )

# Read

# Reads include the food item name and category for display
async def get_food_storage_by_storage_id(
    connection: Connection,
    *,
    household_id: UUID,
    storage_id: UUID
) -> Record | None:

    return await connection.fetchrow(
        """
        SELECT storage.*, item.name, item.category
        FROM food_storage AS storage
        JOIN food_items AS item ON item.fooditem_id = storage.fooditem_id
        WHERE storage.household_id = $1 AND storage.storage_id = $2
        """,
        household_id,
        storage_id
    )

# Pessimistic locking for update
async def get_food_storage_by_storage_id_for_update(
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
        FOR UPDATE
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
        SELECT storage.*, item.name, item.category
        FROM food_storage AS storage
        JOIN food_items AS item ON item.fooditem_id = storage.fooditem_id
        WHERE storage.household_id = $1 AND storage.status = 'AVAILABLE' AND storage.current_quantity > 0
        ORDER BY storage.created_at, storage.storage_id
        """,
        household_id
    )

async def get_food_storage_availability_by_storage_id(
    connection: Connection,
    *,
    household_id: UUID,
    storage_id: UUID
) -> Record | None:

    return await connection.fetchrow(
        """
        SELECT storage_id,  household_id, current_quantity, allocated_quantity,
            current_quantity - allocated_quantity AS remaining_quantity,
            unit, status
        FROM food_storage
        WHERE household_id = $1 AND storage_id = $2
        """,
        household_id,
        storage_id
    )

# Where the household last kept this food, so newly bought food can go to the same place
async def get_latest_storage_location_by_fooditem_id(
    connection: Connection,
    *,
    household_id: UUID,
    fooditem_id: UUID
) -> str | None:

    return await connection.fetchval(
        """
        SELECT storage_location
        FROM food_storage
        WHERE household_id = $1 AND fooditem_id = $2 AND storage_location IS NOT NULL
        ORDER BY created_at DESC, storage_id
        LIMIT 1
        """,
        household_id,
        fooditem_id
    )

async def get_unplanned_food_storage_by_household_id(
    connection: Connection,
    household_id: UUID
) -> list[Record]:

    return await connection.fetch(
        """
        SELECT storage.*, item.name, item.category,
            storage.current_quantity - storage.allocated_quantity AS remaining_quantity
        FROM food_storage AS storage
        JOIN food_items AS item ON item.fooditem_id = storage.fooditem_id
        WHERE storage.household_id = $1 AND storage.status = 'AVAILABLE'
            AND storage.current_quantity - storage.allocated_quantity > 0
        ORDER BY storage.created_at, storage.storage_id
        """,
        household_id
    )

# Food the household used up recently and has none of now, newest first, once per food
async def get_used_up_food_by_household_id(
    connection: Connection,
    *,
    household_id: UUID,
    since: datetime
) -> list[Record]:

    return await connection.fetch(
        """
        SELECT DISTINCT ON (storage.fooditem_id)
            storage.fooditem_id, item.name, item.category, storage.unit,
            (
                SELECT history.change_value::numeric
                FROM food_history AS history
                WHERE history.household_id = storage.household_id AND history.storage_id = storage.storage_id
                    AND history.event_type = 'CREATED'
                ORDER BY history.occurred_at
                LIMIT 1
            ) AS last_quantity,
            storage.updated_at AS used_up_at
        FROM food_storage AS storage
        JOIN food_items AS item ON item.fooditem_id = storage.fooditem_id
        WHERE storage.household_id = $1 AND storage.status = 'CONSUMED' AND storage.updated_at >= $2
            AND NOT EXISTS (
                SELECT 1
                FROM food_storage AS other
                WHERE other.household_id = storage.household_id AND other.fooditem_id = storage.fooditem_id
                    AND other.status = 'AVAILABLE' AND other.current_quantity > 0
            )
        ORDER BY storage.fooditem_id, storage.updated_at DESC
        """,
        household_id,
        since
    )

# Update

async def increase_allocated_quantity(
    connection: Connection,
    *,
    household_id: UUID,
    storage_id: UUID,
    allocated_quantity: Decimal
) -> Record | None:

    return await connection.fetchrow(
        """
        UPDATE food_storage
        SET allocated_quantity = allocated_quantity + $3::numeric, updated_at = CURRENT_TIMESTAMP
        WHERE household_id = $1 AND storage_id = $2 AND status = 'AVAILABLE'
          AND $3::numeric > 0 AND current_quantity - allocated_quantity >= $3::numeric
        RETURNING *
        """,
        household_id,
        storage_id,
        allocated_quantity
    )

# Reservations are released even for stock that has since been used up
async def decrease_allocated_quantity(
    connection: Connection,
    *,
    household_id: UUID,
    storage_id: UUID,
    allocated_quantity: Decimal
) -> Record | None:

    return await connection.fetchrow(
        """
        UPDATE food_storage
        SET allocated_quantity = GREATEST(allocated_quantity - $3::numeric, 0), updated_at = CURRENT_TIMESTAMP
        WHERE household_id = $1 AND storage_id = $2
        RETURNING *
        """,
        household_id,
        storage_id,
        allocated_quantity
    )

async def update_food_storage(
    connection: Connection,
    *,
    household_id: UUID,
    storage_id: UUID,
    current_quantity: Decimal,
    is_opened: bool,
    food_state: str,
    is_leftover: bool,
    storage_location: str | None,
    frozen_at: datetime | None
) -> Record | None:

    return await connection.fetchrow(
        """
        UPDATE food_storage
        SET current_quantity = $3::numeric, 
            is_opened = $4, food_state = $5, is_leftover = $6, storage_location = $7,
            frozen_at = $8, updated_at = CURRENT_TIMESTAMP
        WHERE household_id = $1 AND storage_id = $2 AND status = 'AVAILABLE'
        RETURNING *
        """,
        household_id,
        storage_id,
        current_quantity,
        is_opened,
        food_state,
        is_leftover,
        storage_location,
        frozen_at
    )

async def update_food_storage_quantity_and_status(
    connection: Connection,
    *,
    household_id: UUID,
    storage_id: UUID,
    current_quantity: Decimal,
    status: str
) -> Record | None:

    return await connection.fetchrow(
        """
        UPDATE food_storage
        SET current_quantity = $3::numeric, status = $4, updated_at = CURRENT_TIMESTAMP
        WHERE household_id = $1 AND storage_id = $2
        RETURNING *
        """,
        household_id,
        storage_id,
        current_quantity,
        status
    )
