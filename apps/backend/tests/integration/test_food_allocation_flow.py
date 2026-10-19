import asyncio
from decimal import Decimal
from unittest.mock import AsyncMock
from uuid import UUID, uuid4

import asyncpg
import pytest
from fastapi import HTTPException

from app.repositories.food import food_allocations
from app.services import food as food_service

# Add @pytest.mark.anyio to all tests for async
pytestmark = pytest.mark.anyio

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

    body = response.json()

    allocation = await db_connection.fetchrow(
        "SELECT * FROM food_allocations WHERE allocation_id = $1",
        UUID(body["allocation_id"])
    )

    storage = await db_connection.fetchrow(
        "SELECT * FROM food_storage WHERE storage_id = $1",
        storage_id
    )

    assert allocation["household_id"] == UUID(created_household["household_id"])
    assert allocation["meal_id"] == UUID(created_meal["meal_id"])
    assert allocation["storage_id"] == storage_id
    assert allocation["allocated_quantity"] == Decimal("200.00")
    assert Decimal(body["allocated_quantity"]) == Decimal("200.00")
    assert allocation["status"] == body["status"] == "ACTIVE"
    assert storage["allocated_quantity"] == Decimal("200.00")
    assert storage["current_quantity"] == Decimal("500.25")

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

@pytest.mark.parametrize(
    "allocated_quantity, remaining_quantity",
    [
        ("0.00", "500.25"),
        ("200.00", "300.25"),
        ("500.25", "0.00")
    ]
)
async def test_get_food_storage_availability(
    client,
    authenticated_user,
    created_household,
    created_meal,
    created_food_storage,
    allocated_quantity,
    remaining_quantity
):
    """
    Test
    1. Availability reflects no allocation, partial allocation and full allocation
    2. Actual stock quantity remains unchanged
    """

    household_id = created_household["household_id"]
    storage_id = created_food_storage["storage_id"]

    if Decimal(allocated_quantity) > 0:

        response = await client.post(
            f"/households/{household_id}"
            f"/meals/{created_meal['meal_id']}/allocations",
            headers = { "Authorization": f"Bearer {authenticated_user['token']}" },
            json = {
                "storage_id": storage_id,
                "allocated_quantity": allocated_quantity
            }
        )

        assert response.status_code == 201

    response = await client.get(
        f"/households/{household_id}/food/storage/{storage_id}/availability",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" }
    )

    assert response.status_code == 200

    body = response.json()

    assert body["storage_id"] == storage_id
    assert body["household_id"] == household_id
    assert body["unit"] == "g"
    assert Decimal(body["current_quantity"]) == Decimal("500.25")
    assert Decimal(body["allocated_quantity"]) == Decimal(allocated_quantity)
    assert Decimal(body["remaining_quantity"]) == Decimal(remaining_quantity)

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

async def test_concurrent_food_allocations_cannot_exceed_stock(
    db_connection,
    another_db_connection,
    authenticated_user,
    created_household,
    created_meal,
    created_food_storage
):
    """
    Test
    1. Concurrent reservations use separate database connections
    2. Only one of two excessive combined reservations succeeds
    3. The storage total matches the successful allocation
    """

    household_id = UUID(created_household["household_id"])
    meal_id = UUID(created_meal["meal_id"])
    storage_id = UUID(created_food_storage["storage_id"])

    # Create two concurrent food allocations
    results = await asyncio.wait_for(
        asyncio.gather(
            food_service.create_food_allocation(
                db_connection,
                household_id = household_id,
                user_id = authenticated_user["user_id"],
                meal_id = meal_id,
                storage_id = storage_id,
                allocated_quantity = Decimal("300.00")
            ),
            food_service.create_food_allocation(
                another_db_connection,
                household_id = household_id,
                user_id = authenticated_user["user_id"],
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
    
@pytest.mark.parametrize("membership_status", [None, "INACTIVE"])
@pytest.mark.parametrize(
    "resource",
    [
        "recipes",
        "recipe",
        "meals",
        "meal",
        "allocations",
        "availability"
    ]
)
async def test_read_meal_planning_without_active_membership(
    client,
    db_connection,
    created_household,
    created_recipe,
    created_meal,
    created_food_storage,
    another_user,
    membership_status,
    resource
):
    """
    Test
    1. Non-members and inactive members cannot read household planning data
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

    paths = {
        "recipes": "/recipes",
        "recipe": f"/recipes/{created_recipe['recipe_id']}",
        "meals": "/meals",
        "meal": f"/meals/{created_meal['meal_id']}",
        "allocations": f"/meals/{created_meal['meal_id']}/allocations",
        "availability": (
            f"/food/storage/{created_food_storage['storage_id']}/availability"
        )
    }

    response = await client.get(
        f"/households/{household_id}{paths[resource]}",
        headers = { "Authorization": f"Bearer {another_user['token']}" }
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Active household membership required"

@pytest.mark.parametrize("token", [None, "invalid-token"])
@pytest.mark.parametrize(
    "resource",
    [
        "recipes",
        "recipe",
        "meals",
        "meal",
        "allocations",
        "availability"
    ]
)
async def test_read_planning_requires_authentication(
    client,
    created_household,
    created_recipe,
    created_meal,
    created_food_storage,
    token,
    resource
):
    """
    Test
    1. Missing and invalid tokens cannot read household planning data
    """

    headers = {}

    if token is not None:
        headers["Authorization"] = f"Bearer {token}"

    paths = {
        "recipes": "/recipes",
        "recipe": f"/recipes/{created_recipe['recipe_id']}",
        "meals": "/meals",
        "meal": f"/meals/{created_meal['meal_id']}",
        "allocations": f"/meals/{created_meal['meal_id']}/allocations",
        "availability": (
            f"/food/storage/{created_food_storage['storage_id']}/availability"
        )
    }

    response = await client.get(
        f"/households/{created_household['household_id']}{paths[resource]}",
        headers = headers
    )

    assert response.status_code == 401
