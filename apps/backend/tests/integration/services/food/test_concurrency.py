import asyncio
from decimal import Decimal
from uuid import UUID

import asyncpg
import pytest

from app.services.food import allocations as food_service
from app.services.households.access import HouseholdAccess

# Add @pytest.mark.anyio to all tests for async
pytestmark = pytest.mark.anyio

# Create

async def test_concurrent_food_allocations_cannot_exceed_stock(
    db_connection,
    household_access: HouseholdAccess,
    concurrent_household_access: HouseholdAccess,
    created_meal,
    created_food_storage
):
    """
    Test
    1. Concurrent reservations use separate database connections
    2. Only one of two excessive combined reservations succeeds
    3. The storage total matches the successful allocation
    """

    meal_id = UUID(created_meal["meal_id"])
    storage_id = UUID(created_food_storage["storage_id"])

    # Create two concurrent food allocations
    results = await asyncio.wait_for(
        asyncio.gather(
            food_service.create_food_allocation(
                household_access,
                meal_id = meal_id,
                storage_id = storage_id,
                allocated_quantity = Decimal("300.00")
            ),
            food_service.create_food_allocation(
                concurrent_household_access,
                meal_id = meal_id,
                storage_id = storage_id,
                allocated_quantity = Decimal("300.00")
            ),
            return_exceptions = True
        ),
        timeout = 10
    )

    successes = [result for result in results if isinstance(result, asyncpg.Record)]
    failures = [result for result in results if isinstance(result, Exception)]

    assert len(successes) == 1
    
    assert len(failures) == 1
    assert failures[0].status_code == 409
    assert failures[0].detail == "Insufficient unallocated food quantity"

    storage = await db_connection.fetchrow(
        "SELECT * FROM food_storage WHERE storage_id = $1",
        storage_id
    )

    allocations = await db_connection.fetch(
        "SELECT * FROM food_allocations WHERE storage_id = $1",
        storage_id
    )

    assert storage["allocated_quantity"] == Decimal("300.00")
    assert storage["current_quantity"] == Decimal("500.25")
    assert len(allocations) == 1
    assert allocations[0]["allocated_quantity"] == Decimal("300.00")
