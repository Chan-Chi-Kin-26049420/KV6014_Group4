from decimal import Decimal
from uuid import UUID

import pytest

# Add @pytest.mark.anyio to all tests for async
pytestmark = pytest.mark.anyio

# Create

async def test_create_food_storage_records_history(
    db_connection,
    authenticated_user,
    created_household,
    created_food_storage
):
    """
    Test
    1. Creating food storage records its initial quantity once
    2. History identifies the household, storage and acting user
    """

    household_id = UUID(created_household["household_id"])
    storage_id = UUID(created_food_storage["storage_id"])

    records = await db_connection.fetch(
        """
        SELECT *
        FROM food_history
        WHERE household_id = $1 AND storage_id = $2
        """,
        household_id,
        storage_id
    )

    assert len(records) == 1

    record = records[0]

    assert isinstance(record["history_id"], UUID)
    assert record["household_id"] == household_id
    assert record["storage_id"] == storage_id
    assert record["event_type"] == "CREATED"
    assert record["change_type"] == "CURRENT_QUANTITY"
    assert Decimal(record["change_value"]) == Decimal("500.25")
    assert record["user_id"] == authenticated_user["user_id"]
    assert record["shopping_item_id"] is None
    assert record["occurred_at"] is not None

# Read

async def test_get_food_history(
    client,
    authenticated_user,
    created_household,
    created_food_storage
):
    """
    Test
    1. Storage history can be retrieved through the API
    2. History includes the initial quantity and acting user
    """

    household_id = created_household["household_id"]
    storage_id = created_food_storage["storage_id"]

    response = await client.get(
        f"/households/{household_id}/food/storage/{storage_id}/history",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" }
    )

    assert response.status_code == 200

    body = response.json()

    assert len(body) == 1

    history = body[0]

    assert isinstance(UUID(history["history_id"]), UUID)
    assert history["household_id"] == household_id
    assert history["storage_id"] == storage_id
    assert history["event_type"] == "CREATED"
    assert history["change_type"] == "CURRENT_QUANTITY"
    assert Decimal(history["change_value"]) == Decimal("500.25")
    assert history["user_id"] == str(authenticated_user["user_id"])
    assert history["shopping_item_id"] is None
    assert history["occurred_at"] is not None

async def test_get_food_history_after_clearing_location(
    client,
    authenticated_user,
    created_household,
    created_food_storage
):
    """
    Test
    1. Clearing a location is returned as null in history
    2. The latest update appears before the creation event
    """

    household_id = created_household["household_id"]
    storage_id = created_food_storage["storage_id"]

    response = await client.patch(
        f"/households/{household_id}/food/storage/{storage_id}",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" },
        json = { "storage_location": None }
    )

    assert response.status_code == 200

    response = await client.get(
        f"/households/{household_id}/food/storage/{storage_id}/history",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" }
    )

    assert response.status_code == 200

    body = response.json()

    assert len(body) == 2
    assert body[0]["event_type"] == "UPDATED"
    assert body[0]["change_type"] == "STORAGE_LOCATION"
    assert body[0]["change_value"] is None
    assert body[1]["event_type"] == "CREATED"
    assert body[1]["change_type"] == "CURRENT_QUANTITY"
    assert Decimal(body[1]["change_value"]) == Decimal("500.25")

@pytest.mark.parametrize(
    "action, event_type",
    [
        ("consume", "CONSUMED"),
        ("discard", "DISCARDED")
    ]
)
async def test_get_food_history_after_full_reduction(
    client,
    authenticated_user,
    created_household,
    created_food_storage,
    action,
    event_type
):
    """
    Test
    1. History remains readable after storage is consumed or discarded
    2. Creation, quantity reduction and final status are returned
    """

    household_id = created_household["household_id"]
    storage_id = created_food_storage["storage_id"]

    response = await client.post(
        f"/households/{household_id}/food/storage/{storage_id}/{action}",
        headers = {
            "Authorization": f"Bearer {authenticated_user['token']}"
        },
        json = { "quantity": "500.25" }
    )

    assert response.status_code == 200

    response = await client.get(
        f"/households/{household_id}/food/storage/{storage_id}/history",
        headers = {
            "Authorization": f"Bearer {authenticated_user['token']}"
        }
    )

    assert response.status_code == 200

    body = response.json()

    assert len(body) == 3

    assert {
        (record["event_type"], record["change_type"], record["change_value"])
        for record in body
    } == {
        ("CREATED", "CURRENT_QUANTITY", "500.25"),
        (event_type, "CURRENT_QUANTITY", "-500.25"),
        (event_type, "STATUS", event_type)
    }

async def test_get_food_history_excludes_other_storage(
    client,
    authenticated_user,
    created_household,
    created_food_storage
):
    """
    Test
    1. History only includes events belonging to the requested storage
    2. Another storage record in the same household is excluded
    """

    household_id = created_household["household_id"]
    storage_id = created_food_storage["storage_id"]

    response = await client.post(
        f"/households/{household_id}/food/storage",
        headers = {
            "Authorization": f"Bearer {authenticated_user['token']}"
        },
        json = {
            "fooditem_id": created_food_storage["fooditem_id"],
            "current_quantity": "100.00",
            "unit": "g"
        }
    )

    assert response.status_code == 201

    response = await client.get(
        f"/households/{household_id}/food/storage/{storage_id}/history",
        headers = {
            "Authorization": f"Bearer {authenticated_user['token']}"
        }
    )

    assert response.status_code == 200

    body = response.json()

    assert len(body) == 1
    assert body[0]["storage_id"] == storage_id
    assert body[0]["event_type"] == "CREATED"
    assert body[0]["change_type"] == "CURRENT_QUANTITY"
    assert Decimal(body[0]["change_value"]) == Decimal("500.25")

# Update

@pytest.mark.parametrize(
    "field, value, change_type, change_value",
    [
        (
            "current_quantity",
            "300.25",
            "CURRENT_QUANTITY",
            "-200.00"
        ),
        (
            "current_quantity",
            "600.25",
            "CURRENT_QUANTITY",
            "100.00"
        ),
        (
            "is_opened",
            False,
            "IS_OPENED",
            "false"
        ),
        (
            "food_state",
            "COOKED",
            "FOOD_STATE",
            "COOKED"
        ),
        (
            "is_leftover",
            True,
            "IS_LEFTOVER",
            "true"
        ),
        (
            "storage_location",
            "Freezer",
            "STORAGE_LOCATION",
            "Freezer"
        ),
        (
            "storage_location",
            None,
            "STORAGE_LOCATION",
            None
        )
    ]
)
async def test_update_food_storage_records_history(
    client,
    db_connection,
    authenticated_user,
    created_household,
    created_food_storage,
    field,
    value,
    change_type,
    change_value
):
    """
    Test
    1. Updating a field creates one history record for that change
    2. Quantity history records the difference from the previous quantity
    3. Other fields record their new values
    4. Clearing the storage location records null
    """

    household_id = UUID(created_household["household_id"])
    storage_id = UUID(created_food_storage["storage_id"])

    response = await client.patch(
        f"/households/{household_id}/food/storage/{storage_id}",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" },
        json = {field: value}
    )

    assert response.status_code == 200

    records = await db_connection.fetch(
        """
        SELECT *
        FROM food_history
        WHERE household_id = $1 AND storage_id = $2 AND event_type = 'UPDATED'
        """,
        household_id,
        storage_id
    )

    assert len(records) == 1

    record = records[0]

    assert record["household_id"] == household_id
    assert record["storage_id"] == storage_id
    assert record["event_type"] == "UPDATED"
    assert record["change_type"] == change_type
    assert record["change_value"] == change_value
    assert record["user_id"] == authenticated_user["user_id"]
    assert record["shopping_item_id"] is None

async def test_update_food_storage_records_each_changed_field(
    client,
    db_connection,
    authenticated_user,
    created_household,
    created_food_storage
):
    """
    Test
    1. Updating multiple fields records each actual change
    2. An unchanged field in the same request adds no history
    """

    household_id = UUID(created_household["household_id"])
    storage_id = UUID(created_food_storage["storage_id"])

    response = await client.patch(
        f"/households/{household_id}/food/storage/{storage_id}",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" },
        json = {
            "current_quantity": "300.25",
            "food_state": "COOKED",
            "is_leftover": True,
            "storage_location": "Fridge"
        }
    )

    assert response.status_code == 200

    records = await db_connection.fetch(
        """
        SELECT *
        FROM food_history
        WHERE household_id = $1 AND storage_id = $2
            AND event_type = 'UPDATED'
        """,
        household_id,
        storage_id
    )

    assert len(records) == 3

    changes = {
        record["change_type"]: record["change_value"]
        for record in records
    }

    assert changes == {
        "CURRENT_QUANTITY": "-200.00",
        "FOOD_STATE": "COOKED",
        "IS_LEFTOVER": "true"
    }

async def test_update_food_storage_unchanged_values_add_no_history(
    client,
    db_connection,
    authenticated_user,
    created_household,
    created_food_storage
):
    """
    Test
    1. Submitting existing values does not add history records
    2. Existing history remains unchanged
    """

    household_id = UUID(created_household["household_id"])
    storage_id = UUID(created_food_storage["storage_id"])

    records_before = await db_connection.fetch(
        """
        SELECT *
        FROM food_history
        WHERE household_id = $1 AND storage_id = $2
        ORDER BY history_id
        """,
        household_id,
        storage_id
    )

    response = await client.patch(
        f"/households/{household_id}/food/storage/{storage_id}",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" },
        json = {
            "current_quantity": "500.25",
            "is_opened": True,
            "food_state": "RAW",
            "is_leftover": False,
            "storage_location": "Fridge"
        }
    )

    assert response.status_code == 200

    records_after = await db_connection.fetch(
        """
        SELECT *
        FROM food_history
        WHERE household_id = $1 AND storage_id = $2
        ORDER BY history_id
        """,
        household_id,
        storage_id
    )

    assert records_after == records_before
