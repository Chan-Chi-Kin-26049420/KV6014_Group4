from decimal import Decimal
from unittest.mock import AsyncMock
from uuid import UUID, uuid4

import pytest

from app.repositories.food import allocations as food_allocations

# Add @pytest.mark.anyio to all tests for async
pytestmark = pytest.mark.anyio

# Create

async def test_create_food_allocation(
    client,
    db_connection,
    authenticated_user,
    created_household,
    created_meal,
    created_food_storage
):
    """
    Test
    1. An active member can allocate food to a planned meal
    2. Allocation details and the storage total are updated together
    3. Actual stock quantity remains unchanged
    """

    storage_id = UUID(created_food_storage["storage_id"])

    response = await client.post(
        f"/households/{created_household['household_id']}"
        f"/meals/{created_meal['meal_id']}/allocations",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" },
        json = {
            "storage_id": str(storage_id),
            "allocated_quantity": "200.00"
        }
    )

    assert response.status_code == 201

    allocation = await db_connection.fetchrow(
        "SELECT * FROM food_allocations WHERE allocation_id = $1",
        UUID(response.json()["allocation_id"])
    )

    storage = await db_connection.fetchrow(
        "SELECT * FROM food_storage WHERE storage_id = $1",
        storage_id
    )

    assert allocation["household_id"] == UUID(created_household["household_id"])
    assert allocation["meal_id"] == UUID(created_meal["meal_id"])
    assert allocation["storage_id"] == storage_id
    assert allocation["allocated_quantity"] == Decimal("200.00")
    assert allocation["status"] == "ACTIVE"
    assert storage["allocated_quantity"] == Decimal("200.00")
    assert storage["current_quantity"] == Decimal("500.25")

async def test_food_allocation_rejects_insufficient_quantity(
    client,
    db_connection,
    authenticated_user,
    created_household,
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

    response = await client.post(
        f"/households/{created_household['household_id']}"
        f"/meals/{created_meal['meal_id']}/allocations",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" },
        json = {
            "storage_id": str(storage_id),
            "allocated_quantity": "300.26"
        }
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "Insufficient unallocated food quantity"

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
    authenticated_user,
    created_household,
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

    response = await client.post(
        f"/households/{created_household['household_id']}"
        f"/meals/{created_meal['meal_id']}/allocations",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" },
        json = {
            "storage_id": created_food_storage["storage_id"],
            "allocated_quantity": "200.00"
        }
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "Food can only be allocated to a planned meal"

    allocated_quantity = await db_connection.fetchval(
        "SELECT allocated_quantity FROM food_storage WHERE storage_id = $1",
        UUID(created_food_storage["storage_id"])
    )

    count = await db_connection.fetchval(
        "SELECT COUNT(*) FROM food_allocations"
    )

    assert allocated_quantity == Decimal("0.00")
    assert count == 0

@pytest.mark.parametrize("storage_status", ["CONSUMED", "DISCARDED"])
async def test_food_allocation_requires_available_storage(
    client,
    db_connection,
    authenticated_user,
    created_household,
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

    response = await client.post(
        f"/households/{created_household['household_id']}"
        f"/meals/{created_meal['meal_id']}/allocations",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" },
        json = {
            "storage_id": str(storage_id),
            "allocated_quantity": "200.00"
        }
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "Food storage is not available"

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
    authenticated_user,
    created_household,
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

    response = await client.post(
        f"/households/{created_household['household_id']}"
        f"/meals/{meal_id}/allocations",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" },
        json = {
            "storage_id": created_food_storage["storage_id"],
            "allocated_quantity": "200.00"
        }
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

async def test_food_allocation_rejects_another_household_storage(
    client,
    db_connection,
    another_user,
    another_household,
    another_household_meal,
    created_food_storage
):
    """
    Test
    1. A member cannot allocate another household's storage to their own meal
    2. The other household's allocation total remains unchanged
    """

    response = await client.post(
        f"/households/{another_household['household_id']}"
        f"/meals/{another_household_meal['meal_id']}/allocations",
        headers = { "Authorization": f"Bearer {another_user['token']}" },
        json = {
            "storage_id": created_food_storage["storage_id"],
            "allocated_quantity": "200.00"
        }
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Food storage not found"

    allocated_quantity = await db_connection.fetchval(
        "SELECT allocated_quantity FROM food_storage WHERE storage_id = $1",
        UUID(created_food_storage["storage_id"])
    )

    count = await db_connection.fetchval(
        "SELECT COUNT(*) FROM food_allocations"
    )

    assert allocated_quantity == Decimal("0.00")
    assert count == 0

@pytest.mark.parametrize("membership_status", [None, "INACTIVE"])
async def test_create_food_allocation_without_active_membership(
    client,
    db_connection,
    created_household,
    created_meal,
    created_food_storage,
    another_user,
    membership_status
):
    """
    Test
    1. Non-members and inactive members cannot allocate food
    2. Rejected requests change neither the storage total nor allocation details
    """

    household_id = UUID(created_household["household_id"])

    if membership_status is not None:
        await db_connection.execute(
            """
            INSERT INTO household_memberships (household_id, user_id, role, status)
            VALUES ($1, $2, 'MEMBER', $3)
            """,
            household_id,
            another_user["user_id"],
            membership_status
        )

    response = await client.post(
        f"/households/{household_id}"
        f"/meals/{created_meal['meal_id']}/allocations",
        headers = { "Authorization": f"Bearer {another_user['token']}" },
        json = {
            "storage_id": created_food_storage["storage_id"],
            "allocated_quantity": "200.00"
        }
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Active household membership required"

    allocated_quantity = await db_connection.fetchval(
        "SELECT allocated_quantity FROM food_storage WHERE storage_id = $1",
        UUID(created_food_storage["storage_id"])
    )

    count = await db_connection.fetchval(
        "SELECT COUNT(*) FROM food_allocations"
    )

    assert allocated_quantity == Decimal("0.00")
    assert count == 0

@pytest.mark.parametrize("token", [None, "invalid-token"])
async def test_create_food_allocation_requires_authentication(
    client,
    db_connection,
    created_household,
    created_meal,
    created_food_storage,
    token
):
    """
    Test
    1. Missing and invalid tokens cannot create allocations
    2. Rejected requests change neither the storage total nor allocation details
    """

    headers = {}

    if token is not None:
        headers["Authorization"] = f"Bearer {token}"

    response = await client.post(
        f"/households/{created_household['household_id']}"
        f"/meals/{created_meal['meal_id']}/allocations",
        headers = headers,
        json = {
            "storage_id": created_food_storage["storage_id"],
            "allocated_quantity": "200.00"
        }
    )

    assert response.status_code == 401

    allocated_quantity = await db_connection.fetchval(
        "SELECT allocated_quantity FROM food_storage WHERE storage_id = $1",
        UUID(created_food_storage["storage_id"])
    )

    count = await db_connection.fetchval(
        "SELECT COUNT(*) FROM food_allocations"
    )

    assert allocated_quantity == Decimal("0.00")
    assert count == 0

async def test_food_allocation_rolls_back_when_insert_fails(
    client,
    db_connection,
    authenticated_user,
    created_household,
    created_meal,
    created_food_storage,
    monkeypatch
):
    """
    Test
    1. Failure to insert allocation details rolls back the storage update
    2. No allocation record is inserted
    """

    failed_insert = AsyncMock(
        side_effect = RuntimeError("Allocation insert failed")
    )

    monkeypatch.setattr(
        food_allocations,
        "create_food_allocation",
        failed_insert
    )

    with pytest.raises(RuntimeError, match = "Allocation insert failed"):
        await client.post(
            f"/households/{created_household['household_id']}"
            f"/meals/{created_meal['meal_id']}/allocations",
            headers = { "Authorization": f"Bearer {authenticated_user['token']}" },
            json = {
                "storage_id": created_food_storage["storage_id"],
                "allocated_quantity": "200.00"
            }
        )

    failed_insert.assert_awaited_once()

    storage = await db_connection.fetchrow(
        "SELECT * FROM food_storage WHERE storage_id = $1",
        UUID(created_food_storage["storage_id"])
    )

    count = await db_connection.fetchval(
        "SELECT COUNT(*) FROM food_allocations"
    )

    assert storage["allocated_quantity"] == Decimal("0.00")
    assert storage["current_quantity"] == Decimal("500.25")
    assert count == 0

# Read

async def test_get_active_food_allocations_by_meal_id(
    client,
    authenticated_user,
    created_household,
    created_meal,
    created_food_allocation
):
    """
    Test
    1. Active allocations for the requested meal can be read
    """

    response = await client.get(
        f"/households/{created_household['household_id']}"
        f"/meals/{created_meal['meal_id']}/allocations",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" }
    )

    assert response.status_code == 200
    assert response.json() == [created_food_allocation]
