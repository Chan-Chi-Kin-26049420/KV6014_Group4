from decimal import Decimal
from uuid import UUID

from asyncpg import Connection, Record

# Create

async def create_food_allocation(
    connection: Connection,
    *,
    household_id: UUID,
    storage_id: UUID,
    meal_id: UUID,
    allocated_quantity: Decimal
) -> Record:

    return await connection.fetchrow(
        """
        INSERT INTO food_allocations (household_id, storage_id, meal_id, allocated_quantity)
        VALUES ($1, $2, $3, $4)
        RETURNING *
        """,
        household_id,
        storage_id,
        meal_id,
        allocated_quantity
    )

# Read

async def get_active_food_allocations_by_meal_id(
    connection: Connection,
    *,
    household_id: UUID,
    meal_id: UUID
) -> list[Record]:

    return await connection.fetch(
        """
        SELECT *
        FROM food_allocations
        WHERE household_id = $1 AND meal_id = $2 AND status = 'ACTIVE'
        ORDER BY created_at, allocation_id
        """,
        household_id,
        meal_id
    )

async def get_food_allocation_by_id(
    connection: Connection,
    *,
    household_id: UUID,
    allocation_id: UUID
) -> Record | None:

    return await connection.fetchrow(
        """
        SELECT *
        FROM food_allocations
        WHERE household_id = $1 AND allocation_id = $2
        """,
        household_id,
        allocation_id
    )

async def get_active_food_allocations_by_household_id(
    connection: Connection,
    household_id: UUID
) -> list[Record]:

    return await connection.fetch(
        """
        SELECT allocations.*, storage.fooditem_id, storage.unit, storage.current_quantity,
            storage.allocated_quantity AS storage_allocated_quantity, items.name
        FROM food_allocations AS allocations
        JOIN food_storage AS storage ON storage.household_id = allocations.household_id AND storage.storage_id = allocations.storage_id
        JOIN food_items AS items ON items.fooditem_id = storage.fooditem_id
        WHERE allocations.household_id = $1 AND allocations.status = 'ACTIVE'
        """,
        household_id
    )

# Update

async def update_food_allocation_status(
    connection: Connection,
    *,
    household_id: UUID,
    allocation_id: UUID,
    status: str
) -> Record | None:

    return await connection.fetchrow(
        """
        UPDATE food_allocations
        SET status = $3, updated_at = CURRENT_TIMESTAMP
        WHERE household_id = $1 AND allocation_id = $2
        RETURNING *
        """,
        household_id,
        allocation_id,
        status
    )
