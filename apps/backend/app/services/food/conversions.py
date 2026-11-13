from decimal import Decimal
from uuid import UUID

from asyncpg import Record
from fastapi import HTTPException

from app.repositories.food import (
    allocations as food_allocations,
    conversions,
    history as food_history,
    storage as food_storage,
)
from app.schemas.food.conversions import FoodConversionCreate, FoodConversionSource
from app.services.food.items import get_or_create_food_item
from app.services.food.storage import get_food_storage_by_storage_id, validate_food_storage_available
from app.services.households.access import HouseholdAccess

# Create

async def create_food_conversion(
    household: HouseholdAccess,
    *,
    data: FoodConversionCreate
) -> dict:

    async with household.connection.transaction():

        units = {}

        for source in sorted(data.sources, key = lambda source: str(source.storage_id)):
            units[source.storage_id] = await use_conversion_source(household, source)

        item = await get_or_create_food_item(
            household,
            name = data.name,
            category = data.category,
            default_unit = data.unit
        )

        record = await food_storage.create_food_storage(
            household.connection,
            household_id = household.household_id,
            fooditem_id = item["fooditem_id"],
            current_quantity = data.quantity,
            unit = data.unit,
            is_opened = data.is_opened,
            food_state = data.food_state,
            is_leftover = data.is_leftover,
            storage_location = data.storage_location,
            is_converted = True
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

        for source in data.sources:
            await conversions.create_food_conversion(
                household.connection,
                household_id = household.household_id,
                storage_id = record["storage_id"],
                source_storage_id = source.storage_id,
                quantity = source.quantity,
                unit = units[source.storage_id]
            )

        links = await conversions.get_food_conversions_by_storage_id(
            household.connection,
            household_id = household.household_id,
            storage_id = record["storage_id"]
        )

        return {"storage": dict(record), "made_from": [source_link(link) for link in links]}

async def use_conversion_source(household: HouseholdAccess, source: FoodConversionSource) -> str:

    storage = await food_storage.get_food_storage_by_storage_id_for_update(
        household.connection,
        household_id = household.household_id,
        storage_id = source.storage_id
    )

    if storage is None:
        raise HTTPException(
            status_code = 404,
            detail = "Food storage not found"
        )

    validate_food_storage_available(storage)
    free = max(Decimal(storage["current_quantity"]) - Decimal(storage["allocated_quantity"]), Decimal("0"))

    if source.quantity > free:

        named = await get_food_storage_by_storage_id(household, storage_id = source.storage_id)

        raise HTTPException(
            status_code = 409,
            detail = f"Only {free.normalize():f} {storage['unit']} {named['name']} is free; the rest is reserved for meals"
        )

    remaining = Decimal(storage["current_quantity"]) - source.quantity

    await food_storage.update_food_storage_quantity_and_status(
        household.connection,
        household_id = household.household_id,
        storage_id = source.storage_id,
        current_quantity = remaining,
        status = "AVAILABLE" if remaining > 0 else "CONSUMED"
    )

    await food_history.create_food_history(
        household.connection,
        household_id = household.household_id,
        storage_id = source.storage_id,
        event_type = "CONVERTED",
        change_type = "CURRENT_QUANTITY",
        change_value = str(-source.quantity),
        user_id = household.user_id
    )

    if remaining == 0:
        await food_history.create_food_history(
            household.connection,
            household_id = household.household_id,
            storage_id = source.storage_id,
            event_type = "CONVERTED",
            change_type = "STATUS",
            change_value = "CONSUMED",
            user_id = household.user_id
        )

    return storage["unit"]

# Read

def source_link(record: Record) -> dict:

    return {
        "storage_id": record["source_storage_id"],
        "name": record["source_name"],
        "quantity": record["quantity"],
        "unit": record["unit"],
        "created_at": record["created_at"]
    }

def made_link(record: Record) -> dict:

    return {
        "storage_id": record["storage_id"],
        "name": record["made_name"],
        "quantity": record["quantity"],
        "unit": record["unit"],
        "created_at": record["created_at"]
    }

async def get_food_conversions_by_storage_id(
    household: HouseholdAccess,
    *,
    storage_id: UUID
) -> dict:

    await get_food_storage_by_storage_id(household, storage_id = storage_id)

    records = await conversions.get_food_conversions_by_storage_id(
        household.connection,
        household_id = household.household_id,
        storage_id = storage_id
    )
    
    sources = [
        record 
        for record in records 
        if record["storage_id"] == storage_id
    ]

    return {
        "made_from": [source_link(record) for record in sources],
        "used_for": [made_link(record) for record in records if record["source_storage_id"] == storage_id],
        "can_undo": bool(sources) and await is_made_food_unchanged(household, storage_id = storage_id)
    }

async def is_made_food_unchanged(household: HouseholdAccess, *, storage_id: UUID) -> bool:

    connection = household.connection
    household_id = household.household_id

    made = await food_storage.get_food_storage_by_storage_id(connection, household_id = household_id, storage_id = storage_id)
    history = await food_history.get_food_history_by_storage_id(connection, household_id = household_id, storage_id = storage_id)
    reserved = await food_allocations.count_food_allocations_by_storage_id(connection, household_id = household_id, storage_id = storage_id)

    return made["status"] == "AVAILABLE" and len(history) == 1 and reserved == 0

# Delete

async def delete_food_conversion(
    household: HouseholdAccess,
    *,
    storage_id: UUID
) -> dict:

    connection = household.connection
    household_id = household.household_id

    async with connection.transaction():

        records = await conversions.get_food_conversions_by_storage_id(
            connection, 
            household_id = household_id, 
            storage_id = storage_id
        )
        
        sources = [
            record 
            for record in records 
            if record["storage_id"] == storage_id
        ]

        if not sources:
            raise HTTPException(
                status_code = 404,
                detail = "This food was not made from other food"
            )

        for locked_id in sorted([storage_id, *(record["source_storage_id"] for record in sources)], key = str):
            await food_storage.get_food_storage_by_storage_id_for_update(
                connection, 
                household_id = household_id, 
                storage_id = locked_id
            )

        if not await is_made_food_unchanged(household, storage_id = storage_id):
            raise HTTPException(
                status_code = 409,
                detail = "This food has changed since it was made, so it can no longer be undone. Correct the amounts instead."
            )

        for record in sources:

            source = await food_storage.get_food_storage_by_storage_id(
                connection,
                household_id = household_id,
                storage_id = record["source_storage_id"]
            )

            await food_storage.update_food_storage_quantity_and_status(
                connection,
                household_id = household_id,
                storage_id = record["source_storage_id"],
                current_quantity = Decimal(source["current_quantity"]) + Decimal(record["quantity"]),
                status = "AVAILABLE"
            )

            await food_history.create_food_history(
                connection,
                household_id = household_id,
                storage_id = record["source_storage_id"],
                event_type = "CONVERTED",
                change_type = "UNDONE",
                change_value = str(record["quantity"]),
                user_id = household.user_id
            )

            if source["status"] != "AVAILABLE":
                await food_history.create_food_history(
                    connection,
                    household_id = household_id,
                    storage_id = record["source_storage_id"],
                    event_type = "CONVERTED",
                    change_type = "STATUS",
                    change_value = "AVAILABLE",
                    user_id = household.user_id
                )

        await conversions.delete_converted_food_storage(connection, household_id = household_id, storage_id = storage_id)

        return {"restored": [source_link(record) for record in sources]}
