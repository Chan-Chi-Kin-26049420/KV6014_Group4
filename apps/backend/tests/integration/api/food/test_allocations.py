from decimal import Decimal
from uuid import UUID

import pytest

from app.schemas.households.households import HouseholdResponse
from tests.integration.fixtures.types import AuthenticatedUser
from uuid import uuid4

# Add @pytest.mark.anyio to all tests for async
pytestmark = pytest.mark.anyio

# Create

async def test_reserve_food_for_meal(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    created_meal,
    created_food_storage
):
    """
    Test
    1. An active member can reserve food for a planned meal
    2. Allocation details and the storage total are updated together
    3. Actual stock quantity remains unchanged
    """

    storage_id = UUID(created_food_storage["storage_id"])

    response = await client.patch(
        f"/households/{created_household.household_id}"
        f"/meals/{created_meal['meal_id']}/allocations",
        headers = authenticated_user.headers,
        json = {"allocations": [{
            "storage_id": str(storage_id),
            "allocated_quantity": "200.00"
        }]}
    )

    assert response.status_code == 200, response.text

    # The response lists the food whose free amount changed
    [affected] = response.json()
    assert affected["storage_id"] == str(storage_id)
    assert Decimal(affected["freed"]) == Decimal("-200")
    assert Decimal(affected["free_after"]) == Decimal("300.25")
    assert affected["other_meals"] == []

    allocation = await db_connection.fetchrow(
        "SELECT * FROM food_allocations"
    )

    storage = await db_connection.fetchrow(
        "SELECT * FROM food_storage WHERE storage_id = $1",
        storage_id
    )

    assert allocation["household_id"] == created_household.household_id
    assert allocation["meal_id"] == UUID(created_meal["meal_id"])
    assert allocation["storage_id"] == storage_id
    assert allocation["allocated_quantity"] == Decimal("200.00")
    assert allocation["status"] == "ACTIVE"
    assert storage["allocated_quantity"] == Decimal("200.00")
    assert storage["current_quantity"] == Decimal("500.25")

async def test_food_allocation_rejects_insufficient_quantity(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    created_meal,
    created_food_storage,
    created_food_allocation
):
    """
    Test
    1. Existing allocations reduce the quantity available for new allocations
    2. An excessive allocation changes neither the total nor the details
    """

    storage_id = UUID(created_food_storage["storage_id"])

    count_before = await db_connection.fetchval(
        "SELECT COUNT(*) FROM food_allocations"
    )

    response = await client.patch(
        f"/households/{created_household.household_id}"
        f"/meals/{created_meal['meal_id']}/allocations",
        headers = authenticated_user.headers,
        json = {"allocations": [{
            "storage_id": str(storage_id),
            "allocated_quantity": "500.26"
        }]}
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "Only 300.25 g more Household rice is free"

    allocated_quantity = await db_connection.fetchval(
        "SELECT allocated_quantity FROM food_storage WHERE storage_id = $1",
        storage_id
    )

    count_after = await db_connection.fetchval(
        "SELECT COUNT(*) FROM food_allocations"
    )

    assert allocated_quantity == Decimal("200.00")
    assert count_after == count_before

@pytest.mark.parametrize("meal_status", ["COMPLETED", "CANCELLED"])
async def test_food_allocation_requires_planned_meal(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    created_meal,
    created_food_storage,
    meal_status
):
    """
    Test
    1. Completed and cancelled meals cannot receive new allocations
    2. Rejected requests leave storage and allocation records unchanged
    """

    await db_connection.execute(
        "UPDATE meals SET status = $1 WHERE meal_id = $2",
        meal_status,
        UUID(created_meal["meal_id"])
    )

    response = await client.patch(
        f"/households/{created_household.household_id}"
        f"/meals/{created_meal['meal_id']}/allocations",
        headers = authenticated_user.headers,
        json = {"allocations": [{
            "storage_id": created_food_storage["storage_id"],
            "allocated_quantity": "200.00"
        }]}
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "Reserved food can only change for a planned meal"

    allocated_quantity = await db_connection.fetchval(
        "SELECT allocated_quantity FROM food_storage WHERE storage_id = $1",
        UUID(created_food_storage["storage_id"])
    )

    count = await db_connection.fetchval(
        "SELECT COUNT(*) FROM food_allocations"
    )

    assert allocated_quantity == Decimal("0.00")
    assert count == 0

# Edge cases

@pytest.mark.parametrize("storage_status", ["CONSUMED", "DISCARDED"])
async def test_food_allocation_requires_available_storage(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    created_meal,
    created_food_storage,
    storage_status
):
    """
    Test
    1. Consumed and discarded storage cannot receive new allocations
    2. Rejected requests leave the allocation total and details unchanged
    """

    storage_id = UUID(created_food_storage["storage_id"])

    await db_connection.execute(
        """
        UPDATE food_storage
        SET status = $1, current_quantity = 0
        WHERE storage_id = $2
        """,
        storage_status,
        storage_id
    )

    response = await client.patch(
        f"/households/{created_household.household_id}"
        f"/meals/{created_meal['meal_id']}/allocations",
        headers = authenticated_user.headers,
        json = {"allocations": [{
            "storage_id": str(storage_id),
            "allocated_quantity": "200.00"
        }]}
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "Only 0 g more Household rice is free"

    allocated_quantity = await db_connection.fetchval(
        "SELECT allocated_quantity FROM food_storage WHERE storage_id = $1",
        storage_id
    )

    count = await db_connection.fetchval(
        "SELECT COUNT(*) FROM food_allocations"
    )

    assert allocated_quantity == Decimal("0.00")
    assert count == 0

@pytest.mark.parametrize("meal_case", ["missing", "another_household"])
async def test_food_allocation_rejects_unavailable_meal(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    created_food_storage,
    another_household_meal,
    meal_case
):
    """
    Test
    1. Missing meals and another household's meals cannot receive allocations
    2. Rejected requests do not change the storage allocation total
    """

    meal_id = str(uuid4())

    if meal_case == "another_household":
        meal_id = another_household_meal["meal_id"]

    response = await client.patch(
        f"/households/{created_household.household_id}"
        f"/meals/{meal_id}/allocations",
        headers = authenticated_user.headers,
        json = {"allocations": [{
            "storage_id": created_food_storage["storage_id"],
            "allocated_quantity": "200.00"
        }]}
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Meal not found"

    allocated_quantity = await db_connection.fetchval(
        "SELECT allocated_quantity FROM food_storage WHERE storage_id = $1",
        UUID(created_food_storage["storage_id"])
    )

    count = await db_connection.fetchval(
        "SELECT COUNT(*) FROM food_allocations"
    )

    assert allocated_quantity == Decimal("0.00")
    assert count == 0

async def test_get_active_food_allocations_by_meal_id(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    created_meal,
    created_food_allocation
):
    """
    Test
    1. Active allocations for the requested meal can be read
    2. Released and consumed allocations for that meal are excluded
    3. Active allocations for another meal in the same household are excluded
    """

    household_id = created_household.household_id
    storage_id = UUID(created_food_allocation["storage_id"])
    meal_id = UUID(created_meal["meal_id"])

    async with db_connection.transaction():

        other_meal_id = await db_connection.fetchval(
            """
            INSERT INTO meals (household_id, meal_date, meal_type, description)
            VALUES ($1, DATE '2026-10-22', 'LUNCH', 'Another meal')
            RETURNING meal_id
            """,
            household_id
        )

        await db_connection.execute(
            """
            INSERT INTO food_allocations (
                household_id, storage_id, meal_id, allocated_quantity, status
            )
            VALUES
                ($1, $2, $3, 25.00, 'RELEASED'),
                ($1, $2, $3, 25.00, 'CONSUMED'),
                ($1, $2, $4, 50.00, 'ACTIVE')
            """,
            household_id,
            storage_id,
            meal_id,
            other_meal_id
        )

        await db_connection.execute(
            """
            UPDATE food_storage
            SET current_quantity = 475.25, allocated_quantity = 250.00
            WHERE household_id = $1 AND storage_id = $2
            """,
            household_id,
            storage_id
        )

    response = await client.get(
        f"/households/{created_household.household_id}"
        f"/meals/{created_meal['meal_id']}/allocations",
        headers = authenticated_user.headers
    )

    assert response.status_code == 200

    assert response.json() == [{
        **created_food_allocation,
        "household_id": str(created_household.household_id),
        "meal_id": created_meal["meal_id"],
        "allocated_quantity": "200.00",
        "status": "ACTIVE"
    }]
