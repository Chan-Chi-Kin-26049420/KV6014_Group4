from datetime import date, timedelta
from decimal import Decimal
from uuid import UUID

from asyncpg import Record
from fastapi import HTTPException

from app.repositories.food import allocations as food_allocations, storage as food_storage_repository
from app.repositories.meals import meals, recipes
from app.services.food import storage as food_storage
from app.services.households.access import HouseholdAccess
from app.services.meals.history import create_meal_change

# Create

async def create_meal(
    household: HouseholdAccess,
    *,
    meal_date: date,
    meal_type: str,
    description: str,
    recipe_id: UUID | None = None,
    remarks: str | None = None
) -> Record:

    if recipe_id is not None:

        recipe = await recipes.get_recipe_by_id(
            household.connection,
            household_id = household.household_id,
            recipe_id = recipe_id
        )

        if recipe is None:
            raise HTTPException(
                status_code = 404,
                detail = "Recipe not found"
            )

    async with household.connection.transaction():

        meal = await meals.create_meal(
            household.connection,
            household_id = household.household_id,
            meal_date = meal_date,
            meal_type = meal_type,
            description = description,
            recipe_id = recipe_id,
            # Empty remarks are stored as none, as when a meal is changed
            remarks = remarks or None
        )

        await create_meal_change(
            household,
            meal_id = meal["meal_id"],
            change_type = "CREATED",
            details = {}
        )

        return meal

# Read

def validate_local_date(local_date: date) -> None:

    if abs((local_date - date.today()).days) > 1:
        raise HTTPException(
            status_code = 422,
            detail = "Check the date on your device"
        )

def validate_meal_date(meal_date: date, local_date: date) -> None:

    if meal_date < local_date:
        raise HTTPException(
            status_code = 422,
            detail = "Meals cannot be planned for a past date"
        )

def validate_meal_completion(meal, local_date: date) -> None:

    if meal["status"] != "PLANNED":
        raise HTTPException(
            status_code = 409,
            detail = "Only a planned meal can be marked finished"
        )

    if meal["meal_date"] > local_date:
        raise HTTPException(
            status_code = 409,
            detail = "A meal can be marked finished on or after its day"
        )

def is_upcoming_meal(record, local_date: date) -> bool:

    return record["status"] == "PLANNED" and record["meal_date"] >= local_date

UNFINISHED_DAYS = 7

def is_unfinished_meal(record, local_date: date) -> bool:

    return record["status"] == "PLANNED" and local_date - timedelta(days = UNFINISHED_DAYS) <= record["meal_date"] < local_date

async def get_meals_by_household_id(
    household: HouseholdAccess,
) -> list[Record]:

    return await meals.get_meals_by_household_id(
        household.connection,
        household.household_id
    )

async def get_meal_by_id(
    household: HouseholdAccess,
    *,
    meal_id: UUID
) -> Record:

    record = await meals.get_meal_by_id(
        household.connection,
        household_id = household.household_id,
        meal_id = meal_id
    )

    if record is None:
        raise HTTPException(
            status_code = 404,
            detail = "Meal not found"
        )

    return record

async def get_meal_by_id_for_update(
    household: HouseholdAccess,
    *,
    meal_id: UUID
) -> Record:

    record = await meals.get_meal_by_id_for_update(
        household.connection,
        household_id = household.household_id,
        meal_id = meal_id
    )

    if record is None:
        raise HTTPException(
            status_code = 404,
            detail = "Meal not found"
        )

    return record

# Update

async def complete_meal(
    household: HouseholdAccess,
    *,
    meal_id: UUID,
    local_date: date,
    used: dict[UUID, Decimal] | None = None
) -> Record:
    
    async with household.connection.transaction():

        meal = await get_meal_by_id_for_update(household, meal_id = meal_id)

        validate_meal_completion(meal, local_date)

        allocations = await food_allocations.get_active_food_allocations_by_meal_id(
            household.connection,
            household_id = household.household_id,
            meal_id = meal_id
        )

        if used is not None and set(used) != {allocation["allocation_id"] for allocation in allocations}:
            raise HTTPException(
                status_code = 409,
                detail = "The reserved food changed. Please check the meal again."
            )

        for allocation in sorted(allocations, key = lambda record: str(record["storage_id"])):

            quantity = used[allocation["allocation_id"]] if used is not None else Decimal("0")

            await food_storage_repository.get_food_storage_by_storage_id_for_update(
                household.connection,
                household_id = household.household_id,
                storage_id = allocation["storage_id"]
            )

            await food_storage_repository.decrease_allocated_quantity(
                household.connection,
                household_id = household.household_id,
                storage_id = allocation["storage_id"],
                allocated_quantity = allocation["allocated_quantity"]
            )

            await food_allocations.update_food_allocation_status(
                household.connection,
                household_id = household.household_id,
                allocation_id = allocation["allocation_id"],
                status = "CONSUMED" if quantity > 0 else "RELEASED"
            )

            if quantity > 0:
                await food_storage.decrease_food_storage_quantity(
                    household,
                    storage_id = allocation["storage_id"],
                    quantity = quantity,
                    event_type = "CONSUMED"
                )

        record = await meals.update_meal_status(
            household.connection,
            household_id = household.household_id,
            meal_id = meal_id,
            status = "COMPLETED"
        )

        await create_meal_change(
            household,
            meal_id = meal_id,
            change_type = "COMPLETED",
            details = {}
        )

        return record
