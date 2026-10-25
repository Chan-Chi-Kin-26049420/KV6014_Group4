from decimal import Decimal
from uuid import UUID

import pytest

# Add @pytest.mark.anyio to all tests for async
pytestmark = pytest.mark.anyio
    
# Update

@pytest.mark.parametrize(
    "action, quantity, expected_quantity, expected_status",
    [
        ("consume", "200.10", "300.15", "AVAILABLE"),
        ("discard", "200.10", "300.15", "AVAILABLE"),
        ("consume", "500.25", "0.00", "CONSUMED"),
        ("discard", "500.25", "0.00", "DISCARDED")
    ]
)
async def test_reduce_food_storage_quantity(
    client,
    db_connection,
    authenticated_user,
    created_household,
    created_food_storage,
    action,
    quantity,
    expected_quantity,
    expected_status
):
    """
    Test
    1. Consumption and disposal subtract the exact decimal quantity
    2. Partial reduction keeps storage available
    3. Full reduction sets the corresponding final status
    4. Other storage information remains unchanged
    """

    household_id = created_household["household_id"]
    storage_id = UUID(created_food_storage["storage_id"])

    response = await client.post(
        f"/households/{household_id}/food/storage/{storage_id}/{action}",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" },
        json = { "quantity": quantity }
    )

    assert response.status_code == 200

    record = await db_connection.fetchrow(
        "SELECT * FROM food_storage WHERE storage_id = $1",
        storage_id
    )

    assert record is not None
    assert record["household_id"] == UUID(household_id)
    assert record["current_quantity"] == Decimal(expected_quantity)
    assert record["allocated_quantity"] == Decimal("0.00")
    assert record["status"] == expected_status
    assert record["unit"] == "g"
    assert record["is_opened"] is True
    assert record["food_state"] == "RAW"
    assert record["is_leftover"] is False
    assert record["storage_location"] == "Fridge"

@pytest.mark.parametrize(
    "action, event_type",
    [
        ("consume", "CONSUMED"),
        ("discard", "DISCARDED")
    ]
)
@pytest.mark.parametrize("quantity", ["200.10", "500.25"])
async def test_reduce_food_storage_records_history(
    client,
    db_connection,
    authenticated_user,
    created_household,
    created_food_storage,
    action,
    event_type,
    quantity
):
    """
    Test
    1. Consumption and disposal record a negative quantity change
    2. Full reduction also records a status change
    3. History identifies the acting user
    """

    household_id = UUID(created_household["household_id"])
    storage_id = UUID(created_food_storage["storage_id"])

    response = await client.post(
        f"/households/{household_id}/food/storage/{storage_id}/{action}",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" },
        json = { "quantity": quantity }
    )

    assert response.status_code == 200

    records = await db_connection.fetch(
        """
        SELECT *
        FROM food_history
        WHERE household_id = $1 AND storage_id = $2 AND event_type = $3
        """,
        household_id,
        storage_id,
        event_type
    )

    expected_changes = {
        "CURRENT_QUANTITY": str(-Decimal(quantity))
    }

    if quantity == "500.25":
        expected_changes["STATUS"] = event_type

    assert len(records) == len(expected_changes)

    assert {
        record["change_type"]: record["change_value"]
        for record in records
    } == expected_changes

    for record in records:

        assert record["household_id"] == household_id
        assert record["storage_id"] == storage_id
        assert record["event_type"] == event_type
        assert record["user_id"] == authenticated_user["user_id"]
        assert record["shopping_item_id"] is None
        
@pytest.mark.parametrize("action", ["consume", "discard"])
@pytest.mark.parametrize(
    "quantity, expected_quantity",
    [
        ("400.25", "100.00"),
        ("500.25", "0.00")
    ]
)
async def test_reduce_food_storage_preserves_allocations(
    client,
    db_connection,
    authenticated_user,
    created_household,
    created_food_storage,
    created_food_allocation,
    action,
    quantity,
    expected_quantity
):
    """
    Test
    1. Actual stock can fall below the allocated quantity
    2. Direct consumption and disposal do not change existing allocations
    """

    household_id = created_household["household_id"]
    storage_id = UUID(created_food_storage["storage_id"])
    allocation_id = UUID(created_food_allocation["allocation_id"])

    response = await client.post(
        f"/households/{household_id}/food/storage/{storage_id}/{action}",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" },
        json = { "quantity": quantity }
    )

    assert response.status_code == 200

    storage = await db_connection.fetchrow(
        "SELECT * FROM food_storage WHERE storage_id = $1",
        storage_id
    )

    allocation = await db_connection.fetchrow(
        "SELECT * FROM food_allocations WHERE allocation_id = $1",
        allocation_id
    )

    assert storage is not None
    assert storage["current_quantity"] == Decimal(expected_quantity)
    assert storage["allocated_quantity"] == Decimal("200.00")

    assert allocation is not None
    assert allocation["allocated_quantity"] == Decimal("200.00")
    assert allocation["status"] == "ACTIVE"

@pytest.mark.parametrize("action", ["consume", "discard"])
async def test_reduce_food_storage_rejects_insufficient_quantity(
    client,
    db_connection,
    authenticated_user,
    created_household,
    created_food_storage,
    action
):
    """
    Test
    1. A reduction exceeding the current quantity returns 409
    2. Rejection changes neither storage nor history
    """

    household_id = created_household["household_id"]
    storage_id = UUID(created_food_storage["storage_id"])

    storage_before = await db_connection.fetchrow(
        "SELECT * FROM food_storage WHERE storage_id = $1",
        storage_id
    )

    history_before = await db_connection.fetch(
        "SELECT * FROM food_history WHERE storage_id = $1 ORDER BY history_id",
        storage_id
    )

    response = await client.post(
        f"/households/{household_id}/food/storage/{storage_id}/{action}",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" },
        json = { "quantity": "500.26" }
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "Insufficient food quantity"

    storage_after = await db_connection.fetchrow(
        "SELECT * FROM food_storage WHERE storage_id = $1",
        storage_id
    )

    history_after = await db_connection.fetch(
        "SELECT * FROM food_history WHERE storage_id = $1 ORDER BY history_id",
        storage_id
    )

    assert storage_after == storage_before
    assert history_after == history_before

@pytest.mark.parametrize("action", ["consume", "discard"])
@pytest.mark.parametrize("storage_status", ["CONSUMED", "DISCARDED"])
async def test_reduce_food_storage_rejects_closed_storage(
    client,
    db_connection,
    authenticated_user,
    created_household,
    created_food_storage,
    action,
    storage_status
):
    """
    Test
    1. Consumed and discarded storage cannot be reduced again
    2. Rejection preserves the final status and adds no history
    """

    household_id = created_household["household_id"]
    storage_id = UUID(created_food_storage["storage_id"])

    await db_connection.execute(
        """
        UPDATE food_storage
        SET current_quantity = 0, status = $2
        WHERE storage_id = $1
        """,
        storage_id,
        storage_status
    )

    response = await client.post(
        f"/households/{household_id}/food/storage/{storage_id}/{action}",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" },
        json = { "quantity": "0.01" }
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "Food storage is not available"

    record = await db_connection.fetchrow(
        "SELECT * FROM food_storage WHERE storage_id = $1",
        storage_id
    )

    history_count = await db_connection.fetchval(
        "SELECT COUNT(*) FROM food_history WHERE storage_id = $1",
        storage_id
    )

    assert record is not None
    assert record["current_quantity"] == Decimal("0.00")
    assert record["status"] == storage_status
    assert history_count == 1
    
@pytest.mark.parametrize("action", ["consume", "discard"])
@pytest.mark.parametrize("quantity", ["0", "-1", "0.001", "NaN", None])
async def test_reduce_food_storage_rejects_invalid_quantity(
    client,
    db_connection,
    authenticated_user,
    created_household,
    created_food_storage,
    action,
    quantity
):
    """
    Test
    1. Invalid quantities return a field-specific validation error
    2. Invalid requests do not change storage or add history
    """

    household_id = created_household["household_id"]
    storage_id = UUID(created_food_storage["storage_id"])

    response = await client.post(
        f"/households/{household_id}/food/storage/{storage_id}/{action}",
        headers = {
            "Authorization": f"Bearer {authenticated_user['token']}"
        },
        json = { "quantity": quantity }
    )

    assert response.status_code == 422

    assert any(
        detail["loc"] == ["body", "quantity"]
        for detail in response.json()["detail"]
    )

    record = await db_connection.fetchrow(
        "SELECT * FROM food_storage WHERE storage_id = $1",
        storage_id
    )

    history_count = await db_connection.fetchval(
        "SELECT COUNT(*) FROM food_history WHERE storage_id = $1",
        storage_id
    )

    assert record is not None
    assert record["current_quantity"] == Decimal("500.25")
    assert record["status"] == "AVAILABLE"
    assert history_count == 1
