from decimal import Decimal
from uuid import UUID
from typing import Any

from asyncpg import Connection, Record
from fastapi import HTTPException

from app.repositories.food import food_allocations, food_items, food_storage
from app.repositories.meals import meals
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
    
async def update_food_storage(
    connection: Connection,
    *,
    household_id: UUID,
    user_id: UUID,
    storage_id: UUID,
    changes: dict[str, Any]
) -> Record:

    async with connection.transaction():

        await require_active_membership(
            connection,
            household_id = household_id,
            user_id = user_id
        )

        storage = await food_storage.get_food_storage_by_id_for_update(
            connection,
            household_id = household_id,
            storage_id = storage_id
        )

        if storage is None:

            raise HTTPException(
                status_code = 404,
                detail = "Food storage not found"
            )

        if storage["status"] != "AVAILABLE":

            raise HTTPException(
                status_code = 409,
                detail = "Food storage is not available"
            )

        record = await food_storage.update_food_storage(
            connection,
            household_id = household_id,
            storage_id = storage_id,
            current_quantity = changes.get("current_quantity", storage["current_quantity"]),
            is_opened = changes.get("is_opened", storage["is_opened"]),
            food_state = changes.get("food_state", storage["food_state"]),
            is_leftover = changes.get("is_leftover", storage["is_leftover"]),
            storage_location = changes.get("storage_location", storage["storage_location"])
        )

        if record is None:

            raise HTTPException(
                status_code = 409,
                detail = "Food storage could not be updated"
            )

        return record

# Food allocations

async def create_food_allocation(
    connection: Connection,
    *,
    household_id: UUID,
    user_id: UUID,
    meal_id: UUID,
    storage_id: UUID,
    allocated_quantity: Decimal
) -> Record:

    # Rollback if any not ok
    async with connection.transaction():

        await require_active_membership(
            connection,
            household_id = household_id,
            user_id = user_id
        )

        meal = await meals.get_meal_by_id(
            connection,
            household_id = household_id,
            meal_id = meal_id
        )
        
        # Check if meal is valid

        if meal is None:

            raise HTTPException(
                status_code = 404,
                detail = "Meal not found"
            )

        if meal["status"] != "PLANNED":

            raise HTTPException(
                status_code = 409,
                detail = "Food can only be allocated to a planned meal"
            )

        storage = await food_storage.get_food_storage_by_id_for_update(
            connection,
            household_id = household_id,
            storage_id = storage_id
        )
        
        # Check if storage is valid

        if storage is None:

            raise HTTPException(
                status_code = 404,
                detail = "Food storage not found"
            )

        if storage["status"] != "AVAILABLE":

            raise HTTPException(
                status_code = 409,
                detail = "Food storage is not available"
            )

        if allocated_quantity <= 0:

            raise HTTPException(
                status_code = 422,
                detail = "Allocated quantity must be greater than zero"
            )

        updated_storage = await food_storage.increase_allocated_quantity(
            connection,
            household_id = household_id,
            storage_id = storage_id,
            allocated_quantity = allocated_quantity
        )

        if updated_storage is None:

            raise HTTPException(
                status_code = 409,
                detail = "Insufficient unallocated food quantity"
            )

        return await food_allocations.create_food_allocation(
            connection,
            household_id = household_id,
            storage_id = storage_id,
            meal_id = meal_id,
            allocated_quantity = allocated_quantity
        )

async def get_active_food_allocations_by_meal_id(
    connection: Connection,
    *,
    household_id: UUID,
    user_id: UUID,
    meal_id: UUID
) -> list[Record]:

    await require_active_membership(
        connection,
        household_id = household_id,
        user_id = user_id
    )

    meal = await meals.get_meal_by_id(
        connection,
        household_id = household_id,
        meal_id = meal_id
    )

    if meal is None:

        raise HTTPException(
            status_code = 404,
            detail = "Meal not found"
        )

    return await food_allocations.get_active_food_allocations_by_meal_id(
        connection,
        household_id = household_id,
        meal_id = meal_id
    )

async def get_food_storage_availability_by_id(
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

    record = await food_storage.get_food_storage_availability_by_id(
        connection,
        household_id = household_id,
        storage_id = storage_id
    )

    if record is None:

        raise HTTPException(
            status_code = 404,
            detail = "Food storage not found"
        )

    if record["status"] != "AVAILABLE":

        raise HTTPException(
            status_code = 409,
            detail = "Food storage is not available"
        )

    return record

async def get_unplanned_food_storage_by_household_id(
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

    return await food_storage.get_unplanned_food_storage_by_household_id(
        connection,
        household_id
    )
