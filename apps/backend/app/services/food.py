from decimal import Decimal
from uuid import UUID

from asyncpg import Connection, Record
from fastapi import HTTPException

from app.repositories.food import food_items, food_storage
from app.repositories.households import households, memberships

# Check for active household membership
async def require_active_membership(
    connection: Connection,
    *,
    household_id: UUID,
    user_id: UUID
) -> None:

    household = await households.get_household_by_id(
        connection,
        household_id
    )

    if household is None:
        
        raise HTTPException(
            status_code = 404,
            detail = "Household not found"
        )

    membership = await memberships.get_membership(
        connection,
        household_id = household_id,
        user_id = user_id
    )

    if membership is None or membership["status"] != "ACTIVE":
        
        raise HTTPException(
            status_code = 403,
            detail = "Active household membership required"
        )

# Food items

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

# Food storage

async def create_food_storage(
    connection: Connection,
    *,
    household_id: UUID,
    user_id: UUID,
    fooditem_id: UUID,
    current_quantity: Decimal,
    unit: str,
    is_opened: bool = False,
    food_state: str = "RAW",
    is_leftover: bool = False,
    storage_location: str | None = None
) -> Record:

    await require_active_membership(
        connection,
        household_id = household_id,
        user_id = user_id
    )

    food_item = await food_items.get_food_item_by_id(
        connection,
        fooditem_id
    )

    if food_item is None:
        
        raise HTTPException(
            status_code = 404,
            detail = "Food item not found"
        )

    scope_household_id = food_item["scope_household_id"]

    # Check if that food item belongs to the household
    if scope_household_id is not None and scope_household_id != household_id:
        
        raise HTTPException(
            status_code = 404,
            detail = "Food item not found"
        )

    return await food_storage.create_food_storage(
        connection,
        household_id = household_id,
        fooditem_id = fooditem_id,
        current_quantity = current_quantity,
        unit = unit,
        is_opened = is_opened,
        food_state = food_state,
        is_leftover = is_leftover,
        storage_location = storage_location
    )

async def get_food_storage_by_id(
    connection: Connection,
    *,
    household_id: UUID,
    user_id: UUID,
    storage_id: UUID
) -> Record:

    await require_active_membership(
        connection,
        household_id = household_id,
        user_id = user_id
    )

    record = await food_storage.get_food_storage_by_id(
        connection,
        household_id = household_id,
        storage_id = storage_id
    )

    if record is None:
        
        raise HTTPException(
            status_code = 404,
            detail = "Food storage not found"
        )

    return record

async def get_available_food_storage_by_household_id(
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

    return await food_storage.get_available_food_storage_by_household_id(
        connection,
        household_id
    )
