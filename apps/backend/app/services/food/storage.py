from decimal import Decimal
from uuid import UUID
from typing import Any

from asyncpg import Connection, Record
from fastapi import HTTPException

from app.repositories.food import (
    history as food_history,
    items as food_items,
    storage as food_storage,
)
from app.services.households.permissions import require_active_membership

# Create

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

    async with connection.transaction():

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

        # Check if the food item is visible to the household
        if scope_household_id is not None and scope_household_id != household_id:
            raise HTTPException(
                status_code = 404,
                detail = "Food item not found"
            )

        record = await food_storage.create_food_storage(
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

        await food_history.create_food_history(
            connection,
            household_id = household_id,
            storage_id = record["storage_id"],
            event_type = "CREATED",
            change_type = "CURRENT_QUANTITY",
            change_value = str(record["current_quantity"]),
            user_id = user_id
        )

        return record

# Read

async def get_food_storage_by_storage_id(
    connection: Connection,
    *,
    household_id: UUID,
    user_id: UUID,
    storage_id: UUID
) -> Record:

    """Read storage by its unique storage ID within the supplied household."""

    await require_active_membership(
        connection,
        household_id = household_id,
        user_id = user_id
    )

    record = await food_storage.get_food_storage_by_storage_id(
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

async def get_food_storage_availability_by_storage_id(
    connection: Connection,
    *,
    household_id: UUID,
    user_id: UUID,
    storage_id: UUID
) -> Record:

    """Read stock availability by storage ID within the supplied household."""

    await require_active_membership(
        connection,
        household_id = household_id,
        user_id = user_id
    )

    record = await food_storage.get_food_storage_availability_by_storage_id(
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

# Update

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

        storage = await food_storage.get_food_storage_by_storage_id_for_update(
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

        for field in (
            "current_quantity",
            "is_opened",
            "food_state",
            "is_leftover",
            "storage_location"
        ):

            previous_value = storage[field]
            updated_value = record[field]

            if previous_value == updated_value:
                continue

            if field == "current_quantity":
                change_value = str(updated_value - previous_value)
            elif updated_value is None:
                change_value = None
            elif isinstance(updated_value, bool):
                change_value = "true" if updated_value else "false"
            else:
                change_value = str(updated_value)

            await food_history.create_food_history(
                connection,
                household_id = household_id,
                storage_id = storage_id,
                event_type = "UPDATED",
                change_type = field.upper(),
                change_value = change_value,
                user_id = user_id
            )

        return record

async def decrease_food_storage_quantity(
    connection: Connection,
    *,
    household_id: UUID,
    user_id: UUID,
    storage_id: UUID,
    quantity: Decimal,
    event_type: str
) -> Record:

    if event_type not in ("CONSUMED", "DISCARDED"):
        raise HTTPException(
            status_code = 422,
            detail = "Unsupported food quantity reduction event"
        )

    async with connection.transaction():

        await require_active_membership(
            connection,
            household_id = household_id,
            user_id = user_id
        )

        storage = await food_storage.get_food_storage_by_storage_id_for_update(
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
            
        # Quantity must be positive and finite, and cannot exceed current quantity

        if not quantity.is_finite() or quantity <= 0:
            raise HTTPException(
                status_code = 422,
                detail = "Quantity must be positive and finite"
            )

        if quantity > storage["current_quantity"]:
            raise HTTPException(
                status_code = 409,
                detail = "Insufficient food quantity"
            )

        current_quantity = storage["current_quantity"] - quantity
        storage_status = event_type if current_quantity == 0 else "AVAILABLE"

        record = await food_storage.update_food_storage_quantity_and_status(
            connection,
            household_id = household_id,
            storage_id = storage_id,
            current_quantity = current_quantity,
            status = storage_status
        )

        if record is None:
            raise HTTPException(
                status_code = 409,
                detail = "Food storage could not be updated"
            )

        await food_history.create_food_history(
            connection,
            household_id = household_id,
            storage_id = storage_id,
            event_type = event_type,
            change_type = "CURRENT_QUANTITY",
            change_value = str(-quantity),
            user_id = user_id
        )

        if storage_status != storage["status"]:
            await food_history.create_food_history(
                connection,
                household_id = household_id,
                storage_id = storage_id,
                event_type = event_type,
                change_type = "STATUS",
                change_value = storage_status,
                user_id = user_id
            )

        return record
