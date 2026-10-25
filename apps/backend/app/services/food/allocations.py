from decimal import Decimal
from uuid import UUID

from asyncpg import Connection, Record
from fastapi import HTTPException

from app.repositories.food import (
    allocations as food_allocations,
    storage as food_storage,
)
from app.repositories.meals import meals
from app.services.households.permissions import require_active_membership

# Create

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

        storage = await food_storage.get_food_storage_by_storage_id_for_update(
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

# Read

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
