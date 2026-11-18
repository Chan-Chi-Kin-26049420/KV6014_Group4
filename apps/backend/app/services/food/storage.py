from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any
from uuid import UUID

from asyncpg import Record
from fastapi import HTTPException

from app.repositories.food import (
    allocations as food_allocations,
    history as food_history,
    items as food_items,
    storage as food_storage,
)
from app.schemas.food.storage import FoodShortage
from app.services.households.access import HouseholdAccess
from app.services.meals.history import create_meal_change

# Create

async def create_food_storage(
    household: HouseholdAccess,
    *,
    fooditem_id: UUID,
    current_quantity: Decimal,
    unit: str,
    is_opened: bool = False,
    food_state: str = "RAW",
    is_leftover: bool = False,
    storage_location: str | None = None
) -> Record:

    async with household.connection.transaction():

        food_item = await food_items.get_food_item_by_id(
            household.connection,
            fooditem_id
        )

        if food_item is None:
            raise HTTPException(
                status_code = 404,
                detail = "Food item not found"
            )

        scope_household_id = food_item["scope_household_id"]

        if scope_household_id is not None and scope_household_id != household.household_id:
            raise HTTPException(
                status_code = 404,
                detail = "Food item not found"
            )

        record = await food_storage.create_food_storage(
            household.connection,
            household_id = household.household_id,
            fooditem_id = fooditem_id,
            current_quantity = current_quantity,
            unit = unit,
            is_opened = is_opened,
            food_state = food_state,
            is_leftover = is_leftover,
            storage_location = storage_location
        )

        await food_history.create_food_history(
            household.connection,
            household_id = household.household_id,
            storage_id = record["storage_id"],
            event_type = "CREATED",
            change_type = "CURRENT_QUANTITY",
            change_value = str(record["current_quantity"]),
            user_id = household.user_id
        )

        return record

# Read

def validate_food_storage_available(record) -> None:

    if record["status"] != "AVAILABLE":
        raise HTTPException(
            status_code = 409,
            detail = "Food storage is not available"
        )

def validate_food_storage_quantity(record, quantity: Decimal | None) -> None:

    validate_food_storage_available(record)

    if quantity is None:
        return

    if not quantity.is_finite() or quantity < 0:
        raise HTTPException(
            status_code = 422,
            detail = "Quantity must be non-negative and finite"
        )

def validate_food_reduction(record, quantity: Decimal) -> Decimal:

    validate_food_storage_available(record)

    if not quantity.is_finite() or quantity <= 0:
        raise HTTPException(
            status_code = 422,
            detail = "Quantity must be positive and finite"
        )

    if quantity > record["current_quantity"]:
        raise HTTPException(
            status_code = 409,
            detail = "Insufficient food quantity"
        )

    remaining = record["current_quantity"] - quantity
    validate_food_storage_quantity(record, remaining)

    return remaining

def validate_food_units(item_unit: str, storage_unit: str) -> None:

    if item_unit.casefold() != storage_unit.casefold():
        raise HTTPException(
            status_code = 422,
            detail = "The food units must match."
        )

def get_food_status_after_reduction(quantity: Decimal, event_type: str) -> str:

    return event_type if quantity == 0 else "AVAILABLE"

def get_food_shortage(record) -> FoodShortage | None:

    shortage = record["allocated_quantity"] - record["current_quantity"]

    if shortage <= 0:
        return None

    return FoodShortage(
        current_quantity = record["current_quantity"],
        allocated_quantity = record["allocated_quantity"],
        shortage_quantity = shortage,
        unit = record["unit"]
    )

async def get_food_storage_by_storage_id(
    household: HouseholdAccess,
    *,
    storage_id: UUID
) -> Record:

    record = await food_storage.get_food_storage_by_storage_id(
        household.connection,
        household_id = household.household_id,
        storage_id = storage_id
    )

    if record is None:
        raise HTTPException(
            status_code = 404,
            detail = "Food storage not found"
        )

    return record

async def get_available_food_storage_by_household_id(
    household: HouseholdAccess,
) -> list[Record]:

    return await food_storage.get_available_food_storage_by_household_id(
        household.connection,
        household.household_id
    )

async def get_food_storage_availability_by_storage_id(
    household: HouseholdAccess,
    *,
    storage_id: UUID
) -> Record:

    record = await food_storage.get_food_storage_availability_by_storage_id(
        household.connection,
        household_id = household.household_id,
        storage_id = storage_id
    )

    if record is None:
        raise HTTPException(
            status_code = 404,
            detail = "Food storage not found"
        )

    validate_food_storage_available(record)

    return record

async def get_unplanned_food_storage_by_household_id(
    household: HouseholdAccess,
) -> list[Record]:

    return await food_storage.get_unplanned_food_storage_by_household_id(
        household.connection,
        household.household_id
    )

USED_UP_DAYS = 14

async def get_used_up_food_by_household_id(
    household: HouseholdAccess,
) -> list[Record]:

    return await food_storage.get_used_up_food_by_household_id(
        household.connection,
        household_id = household.household_id,
        since = datetime.now(timezone.utc) - timedelta(days = USED_UP_DAYS)
    )

# Update

async def update_food_storage(
    household: HouseholdAccess,
    *,
    storage_id: UUID,
    changes: dict[str, Any]
) -> Record:

    async with household.connection.transaction():

        storage = await food_storage.get_food_storage_by_storage_id_for_update(
            household.connection,
            household_id = household.household_id,
            storage_id = storage_id
        )

        if storage is None:
            raise HTTPException(
                status_code = 404,
                detail = "Food storage not found"
            )

        validate_food_storage_quantity(storage, changes.get("current_quantity"))

        frozen_at = storage["frozen_at"]

        if "is_frozen" in changes:
            frozen_at = (frozen_at or datetime.now(timezone.utc)) if changes["is_frozen"] else None

        record = await food_storage.update_food_storage(
            household.connection,
            household_id = household.household_id,
            storage_id = storage_id,
            current_quantity = changes.get("current_quantity", storage["current_quantity"]),
            is_opened = changes.get("is_opened", storage["is_opened"]),
            food_state = changes.get("food_state", storage["food_state"]),
            is_leftover = changes.get("is_leftover", storage["is_leftover"]),
            storage_location = changes.get("storage_location", storage["storage_location"]),
            frozen_at = frozen_at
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
                household.connection,
                household_id = household.household_id,
                storage_id = storage_id,
                event_type = "UPDATED",
                change_type = field.upper(),
                change_value = change_value,
                user_id = household.user_id
            )

        if (storage["frozen_at"] is None) != (record["frozen_at"] is None):
            await food_history.create_food_history(
                household.connection,
                household_id = household.household_id,
                storage_id = storage_id,
                event_type = "UPDATED",
                change_type = "IS_FROZEN",
                change_value = "true" if record["frozen_at"] is not None else "false",
                user_id = household.user_id
            )

        # Setting the amount to 0 means the food is used up
        if record["current_quantity"] == 0:

            await release_food_storage_allocations(household, storage_id = storage_id)

            record = await food_storage.update_food_storage_quantity_and_status(
                household.connection,
                household_id = household.household_id,
                storage_id = storage_id,
                current_quantity = Decimal("0"),
                status = "CONSUMED"
            )

            await food_history.create_food_history(
                household.connection,
                household_id = household.household_id,
                storage_id = storage_id,
                event_type = "UPDATED",
                change_type = "STATUS",
                change_value = "CONSUMED",
                user_id = household.user_id
            )

        return record

async def decrease_food_storage_quantity(
    household: HouseholdAccess,
    *,
    storage_id: UUID,
    quantity: Decimal,
    event_type: str
) -> Record:

    if event_type not in ("CONSUMED", "DISCARDED"):
        raise HTTPException(
            status_code = 422,
            detail = "Unsupported food quantity reduction event"
        )

    async with household.connection.transaction():

        storage = await food_storage.get_food_storage_by_storage_id_for_update(
            household.connection,
            household_id = household.household_id,
            storage_id = storage_id
        )

        if storage is None:
            raise HTTPException(
                status_code = 404,
                detail = "Food storage not found"
            )
            
        current_quantity = validate_food_reduction(storage, quantity)
        storage_status = get_food_status_after_reduction(current_quantity, event_type)

        if storage_status != "AVAILABLE":
            await release_food_storage_allocations(household, storage_id = storage_id)

        record = await food_storage.update_food_storage_quantity_and_status(
            household.connection,
            household_id = household.household_id,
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
            household.connection,
            household_id = household.household_id,
            storage_id = storage_id,
            event_type = event_type,
            change_type = "CURRENT_QUANTITY",
            change_value = str(-quantity),
            user_id = household.user_id
        )

        if storage_status != storage["status"]:
            await food_history.create_food_history(
                household.connection,
                household_id = household.household_id,
                storage_id = storage_id,
                event_type = event_type,
                change_type = "STATUS",
                change_value = storage_status,
                user_id = household.user_id
            )

        return record

async def release_food_storage_allocations(household: HouseholdAccess, *, storage_id: UUID) -> None:

    allocations = await food_allocations.get_active_food_allocations_by_storage_id(
        household.connection,
        household_id = household.household_id,
        storage_id = storage_id
    )

    if not allocations:
        return

    food = await food_storage.get_food_storage_by_storage_id(
        household.connection,
        household_id = household.household_id,
        storage_id = storage_id
    )

    for allocation in allocations:

        await food_allocations.update_food_allocation_status(
            household.connection,
            household_id = household.household_id,
            allocation_id = allocation["allocation_id"],
            status = "RELEASED"
        )

        await create_meal_change(
            household,
            meal_id = allocation["meal_id"],
            change_type = "FOOD_RELEASED",
            details = {"storage_id": storage_id, "name": food["name"], "unit": food["unit"], "quantity": allocation["allocated_quantity"]}
        )

    await food_storage.decrease_allocated_quantity(
        household.connection,
        household_id = household.household_id,
        storage_id = storage_id,
        allocated_quantity = sum((Decimal(allocation["allocated_quantity"]) for allocation in allocations), Decimal("0"))
    )
