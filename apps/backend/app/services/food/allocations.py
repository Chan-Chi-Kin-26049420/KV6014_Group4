from decimal import Decimal
from uuid import UUID

from asyncpg import Record
from fastapi import HTTPException

from app.repositories.food import (
    allocations as food_allocations,
    storage as food_storage,
)
from app.repositories.meals import meals
from app.services.households.access import HouseholdAccess
from app.services.meals import changes as meal_changes

# Create

async def create_food_allocation(
    household: HouseholdAccess,
    *,
    meal_id: UUID,
    storage_id: UUID,
    allocated_quantity: Decimal
) -> Record:
    """ Reserve more of a food for a planned meal, in one transaction, while that much is free """

    if allocated_quantity <= 0:
        raise HTTPException(
            status_code = 422,
            detail = "Allocated quantity must be greater than zero"
        )

    async with household.connection.transaction():

        await get_planned_meal_for_update(household, meal_id = meal_id)
        await get_available_storage_for_update(household, storage_id = storage_id)

        updated_storage = await food_storage.increase_allocated_quantity(
            household.connection,
            household_id = household.household_id,
            storage_id = storage_id,
            allocated_quantity = allocated_quantity
        )

        if updated_storage is None:
            raise HTTPException(
                status_code = 409,
                detail = "Insufficient unallocated food quantity"
            )

        return await create_or_add_meal_allocation(household, meal_id = meal_id, storage_id = storage_id, allocated_quantity = allocated_quantity)

async def create_or_add_meal_allocation(household: HouseholdAccess, *, meal_id: UUID, storage_id: UUID, allocated_quantity: Decimal) -> Record:
    """ Reserving more of a food the meal already has adds to that reservation; the change is recorded on the meal """

    food = await food_storage.get_food_storage_by_storage_id(
        household.connection,
        household_id = household.household_id,
        storage_id = storage_id
    )
    existing = [
        allocation
        for allocation in await food_allocations.get_active_food_allocations_by_meal_id(
            household.connection,
            household_id = household.household_id,
            meal_id = meal_id
        )
        if allocation["storage_id"] == storage_id
    ]

    if existing:

        reserved = Decimal(existing[0]["allocated_quantity"])
        record = await food_allocations.update_food_allocation_quantity(
            household.connection,
            household_id = household.household_id,
            allocation_id = existing[0]["allocation_id"],
            allocated_quantity = reserved + allocated_quantity
        )
        change_type = "FOOD_CHANGED"
        details = {"from": reserved, "to": reserved + allocated_quantity}

    else:

        record = await food_allocations.create_food_allocation(
            household.connection,
            household_id = household.household_id,
            storage_id = storage_id,
            meal_id = meal_id,
            allocated_quantity = allocated_quantity
        )
        change_type = "FOOD_RESERVED"
        details = {"quantity": allocated_quantity}

    await meal_changes.create_meal_change(
        household,
        meal_id = meal_id,
        change_type = change_type,
        details = {"storage_id": storage_id, "name": food["name"], "unit": food["unit"], **details}
    )

    return record

# Read

async def get_planned_meal_for_update(household: HouseholdAccess, *, meal_id: UUID) -> Record:
    """ Lock the meal; only a planned meal takes food """

    meal = await meals.get_meal_by_id_for_update(
        household.connection,
        household_id = household.household_id,
        meal_id = meal_id
    )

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

    return meal

async def get_available_storage_for_update(household: HouseholdAccess, *, storage_id: UUID) -> Record:
    """ Lock the food; only available food can be reserved """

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

    if storage["status"] != "AVAILABLE":
        raise HTTPException(
            status_code = 409,
            detail = "Food storage is not available"
        )

    return storage

async def get_active_food_allocations_by_meal_id(
    household: HouseholdAccess,
    *,
    meal_id: UUID
) -> list[Record]:

    meal = await meals.get_meal_by_id(
        household.connection,
        household_id = household.household_id,
        meal_id = meal_id
    )

    if meal is None:
        raise HTTPException(
            status_code = 404,
            detail = "Meal not found"
        )

    return await food_allocations.get_active_food_allocations_by_meal_id(
        household.connection,
        household_id = household.household_id,
        meal_id = meal_id
    )

# The planned meals that keep some of this food
async def get_food_reservations_by_storage_id(
    household: HouseholdAccess,
    *,
    storage_id: UUID
) -> list[dict]:

    storage = await food_storage.get_food_storage_by_storage_id(
        household.connection,
        household_id = household.household_id,
        storage_id = storage_id
    )

    if storage is None:
        raise HTTPException(
            status_code = 404,
            detail = "Food storage not found"
        )

    records = await food_allocations.get_active_food_allocations_by_storage_ids(
        household.connection,
        household_id = household.household_id,
        storage_ids = [storage_id]
    )

    return [
        {
            "meal_id": record["meal_id"],
            "date": record["meal_date"],
            "type": record["meal_type"],
            "description": record["description"],
            "allocated_quantity": record["allocated_quantity"]
        }
        for record in records
    ]
