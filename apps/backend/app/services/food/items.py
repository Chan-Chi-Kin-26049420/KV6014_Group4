from uuid import UUID

from asyncpg import Connection, Record

from app.repositories.food import items as food_items
from app.services.households.permissions import require_active_membership

# Create

async def create_food_item(
    connection: Connection,
    *,
    household_id: UUID,
    user_id: UUID,
    name: str,
    category: str | None,
    default_unit: str
) -> Record:

    await require_active_membership(
        connection,
        household_id = household_id,
        user_id = user_id
    )

    return await food_items.create_food_item(
        connection,
        scope_household_id = household_id,
        name = name,
        category = category,
        default_unit = default_unit
    )

# Read

async def get_visible_food_items_by_household_id(
    connection: Connection,
    *,
    household_id: UUID,
    user_id: UUID
) -> list[Record]:

    await require_active_membership(
        connection,
        household_id = household_id,
        user_id = user_id
    )

    return await food_items.get_visible_food_items_by_household_id(
        connection,
        household_id
    )
