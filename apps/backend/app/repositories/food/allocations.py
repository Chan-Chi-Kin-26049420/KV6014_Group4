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

async def get_active_food_allocations_by_storage_id(
    connection: Connection,
    *,
    household_id: UUID,
    storage_id: UUID
) -> list[Record]:

    return await connection.fetch(
        """
        SELECT *
        FROM food_allocations
        WHERE household_id = $1 AND storage_id = $2 AND status = 'ACTIVE'
        ORDER BY created_at, allocation_id
        """,
        household_id,
        storage_id
    )

async def get_active_food_allocations_by_storage_ids(
    connection: Connection,
    *,
    household_id: UUID,
    storage_ids: list[UUID],
    exclude_meal_id: UUID | None = None
) -> list[Record]:

    return await connection.fetch(
        """
        SELECT allocations.storage_id, meals.meal_id, meals.meal_date, meals.meal_type, meals.description,
            SUM(allocations.allocated_quantity) AS allocated_quantity
        FROM food_allocations AS allocations
        JOIN meals ON meals.household_id = allocations.household_id AND meals.meal_id = allocations.meal_id
        WHERE allocations.household_id = $1 AND allocations.storage_id = ANY($2::uuid[])
          AND allocations.status = 'ACTIVE' AND meals.status = 'PLANNED' AND meals.meal_id IS DISTINCT FROM $3::uuid
        GROUP BY allocations.storage_id, meals.meal_id
        ORDER BY meals.meal_date, array_position(ARRAY['BREAKFAST', 'LUNCH', 'DINNER', 'SNACK'], meals.meal_type), meals.meal_id
        """,
        household_id,
        storage_ids,
        exclude_meal_id
    )

async def count_food_allocations_by_storage_id(
    connection: Connection,
    *,
    household_id: UUID,
    storage_id: UUID
) -> int:

    return await connection.fetchval(
        "SELECT COUNT(*) FROM food_allocations WHERE household_id = $1 AND storage_id = $2",
        household_id,
        storage_id
    )

# Update

async def update_food_allocation_quantity(
    connection: Connection,
    *,
    household_id: UUID,
    allocation_id: UUID,
    allocated_quantity: Decimal
) -> Record | None:

    return await connection.fetchrow(
        """
        UPDATE food_allocations
        SET allocated_quantity = $3, updated_at = CURRENT_TIMESTAMP
        WHERE household_id = $1 AND allocation_id = $2
        RETURNING *
        """,
        household_id,
        allocation_id,
        allocated_quantity
    )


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
