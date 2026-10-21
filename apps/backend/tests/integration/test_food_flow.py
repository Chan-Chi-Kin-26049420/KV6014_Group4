from decimal import Decimal
from uuid import UUID, uuid4

import pytest

from app.repositories.food import food_items

# Add @pytest.mark.anyio to all tests for async
pytestmark = pytest.mark.anyio

# Food item creation

async def test_create_food_item(
    client,
    db_connection,
    authenticated_user,
    created_household
):
    """
    Test
    1. Creating a food item saves its information
    2. The food item belongs to the household specified
    """

    household_id = UUID(created_household["household_id"])

    data = {
        "name": "Custom rice",
        "category": "Grains",
        "default_unit": "g"
    }

    response = await client.post(
        f"/households/{created_household['household_id']}/food/items",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" },
        json = data
    )

    assert response.status_code == 201, response.text

    body = response.json()
    fooditem_id = UUID(body["fooditem_id"])

    # Read the saved food item through the real repository

    record = await food_items.get_food_item_by_id(
        db_connection,
        fooditem_id
    )

    # Test if record is same as inserted
    assert record is not None
    assert record["scope_household_id"] == household_id
    assert record["name"] == data["name"]
    assert record["category"] == data["category"]
    assert record["default_unit"] == data["default_unit"]

@pytest.mark.parametrize("membership_status", [None, "INACTIVE"])
async def test_create_food_item_without_active_membership(
    client,
    db_connection,
    created_household,
    another_user,
    membership_status
):
    """
    Test
    1. Non-members and inactive members cannot create household food items
    2. Rejected requests do not add visible food items
    """

    household_id = UUID(created_household["household_id"])

    # For non-members, do not create a membership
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

    items_before = await food_items.get_visible_food_items_by_household_id(
        db_connection,
        household_id
    )

    response = await client.post(
        f"/households/{household_id}/food/items",
        headers = { "Authorization": f"Bearer {another_user['token']}" },
        json = {
            "name": "Unauthorized food",
            "category": None,
            "default_unit": "g"
        }
    )

    assert response.status_code == 403, response.text
    assert response.json()["detail"] == "Active household membership required"

    items_after = await food_items.get_visible_food_items_by_household_id(
        db_connection,
        household_id
    )

    item_ids_before = {
        record["fooditem_id"]
        for record in items_before
    }

    item_ids_after = {
        record["fooditem_id"]
        for record in items_after
    }

    assert item_ids_after == item_ids_before

# Food item visibility

async def test_food_items_exclude_other_households(
    client,
    db_connection,
    authenticated_user,
    created_household,
    created_food_item,
    another_household_food_item
):
    """
    Test
    1. Common food items are visible to the household
    2. The household's own custom food items are visible
    3. Another household's private food items are not visible
    """

    # Create a shared item without depending on specific seed names or IDs

    common_food_item = await food_items.create_food_item(
        db_connection,
        scope_household_id = None,
        name = "Rice",
        category = "Grains",
        default_unit = "g"
    )

    response = await client.get(
        f"/households/{created_household['household_id']}/food/items",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" }
    )

    assert response.status_code == 200, response.text

    items = {
        item["fooditem_id"]: item
        for item in response.json()
    }

    common_fooditem_id = str(common_food_item["fooditem_id"])

    assert common_fooditem_id in items
    assert items[common_fooditem_id]["scope_household_id"] is None
    assert created_food_item["fooditem_id"] in items
    assert another_household_food_item["fooditem_id"] not in items

# Food storage

@pytest.mark.parametrize("item_scope", ["household", "common"])
@pytest.mark.parametrize("actor", ["owner", "member"])
async def test_create_food_storage(
    client,
    db_connection,
    authenticated_user,
    another_user,
    created_household,
    storage_data,
    item_scope,
    actor
):
    """
    Test
    1. Active owners and members can create food storage
    2. Common and own-household food items can be used
    3. The response and database contain the supplied information
    """

    household_id = UUID(created_household["household_id"])
    user = authenticated_user

    # Prepare another active member when testing member access
    if actor == "member":

        await db_connection.execute(
            """
            INSERT INTO household_memberships (household_id, user_id, role, status)
            VALUES ($1, $2, 'MEMBER', 'ACTIVE')
            """,
            household_id,
            another_user["user_id"]
        )

        user = another_user

    headers = { "Authorization": f"Bearer {user['token']}" }
    data = storage_data.copy()

    # Use a common food item when testing the common catalogue

    if item_scope == "common":

        common_food_item = await food_items.create_food_item(
            db_connection,
            scope_household_id = None,
            name = "Rice",
            category = "Grains",
            default_unit = "g"
        )

        data["fooditem_id"] = str(common_food_item["fooditem_id"])

    response = await client.post(
        f"/households/{created_household['household_id']}/food/storage",
        headers = headers,
        json = data
    )

    assert response.status_code == 201, response.text

    body = response.json()
    storage_id = UUID(body["storage_id"])

    # Test the data stored in database using the storage_id returned

    record = await db_connection.fetchrow(
        "SELECT * FROM food_storage WHERE storage_id = $1",
        storage_id
    )

    assert record is not None
    assert record["household_id"] == household_id
    assert record["fooditem_id"] == UUID(data["fooditem_id"])
    assert record["current_quantity"] == Decimal("500.25")
    assert record["unit"] == data["unit"]
    assert record["is_opened"] == data["is_opened"]
    assert record["food_state"] == data["food_state"]
    assert record["is_leftover"] == data["is_leftover"]
    assert record["storage_location"] == data["storage_location"]

async def test_get_food_storage_by_id(
    client,
    authenticated_user,
    created_household,
    created_food_storage
):
    """
    Test
    1. An active household member can retrieve a storage record
    2. The response contains the correct storage information
    """

    household_id = created_household["household_id"]
    storage_id = created_food_storage["storage_id"]

    response = await client.get(
        f"/households/{household_id}/food/storage/{storage_id}",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" }
    )

    assert response.status_code == 200, response.text
    assert response.json() == created_food_storage
    
async def test_get_available_food_storage_by_household_id(
    client,
    authenticated_user,
    created_household,
    created_food_storage
):
    """
    Test
    1. An active household member can retrieve available storage
    2. The list contains the newly created storage record
    """

    household_id = created_household["household_id"]

    response = await client.get(
        f"/households/{household_id}/food/storage",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" }
    )

    assert response.status_code == 200, response.text
    assert response.json() == [created_food_storage]

@pytest.mark.parametrize("membership_status", [None, "INACTIVE"])
async def test_create_food_storage_without_active_membership(
    client,
    db_connection,
    created_household,
    another_user,
    storage_data,
    membership_status
):
    """
    Test
    1. Non-members and inactive members cannot create household food storage
    2. Rejected requests do not create storage records
    """

    household_id = UUID(created_household["household_id"])

    # For non-members, do not create a membership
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

    count_before = await db_connection.fetchval(
        "SELECT COUNT(*) FROM food_storage"
    )

    response = await client.post(
        f"/households/{household_id}/food/storage",
        headers = { "Authorization": f"Bearer {another_user['token']}" },
        json = storage_data
    )

    assert response.status_code == 403, response.text
    assert response.json()["detail"] == "Active household membership required"

    assert await db_connection.fetchval(
        "SELECT COUNT(*) FROM food_storage"
    ) == count_before
    
# Food storage update

@pytest.mark.parametrize(
    "field, value",
    [
        ("current_quantity", "200.25"),
        ("is_opened", False),
        ("food_state", "COOKED"),
        ("is_leftover", True),
        ("storage_location", "Freezer"),
        ("storage_location", None)
    ]
)
async def test_update_food_storage_selected_field(
    client,
    db_connection,
    authenticated_user,
    created_household,
    created_food_storage,
    created_food_allocation,
    field,
    value
):
    """
    Test
    1. A supplied storage field is updated
    2. Omitted fields retain their existing values
    3. Allocated quantity and food identity remain unchanged
    4. Storage location can be explicitly cleared
    """

    storage_id = UUID(created_food_storage["storage_id"])

    response = await client.patch(
        f"/households/{created_household['household_id']}"
        f"/food/storage/{storage_id}",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" },
        json = { field: value }
    )

    assert response.status_code == 200

    record = await db_connection.fetchrow(
        "SELECT * FROM food_storage WHERE storage_id = $1",
        storage_id
    )

    expected = {
        "current_quantity": Decimal("500.25"),
        "is_opened": True,
        "food_state": "RAW",
        "is_leftover": False,
        "storage_location": "Fridge"
    }

    if field == "current_quantity":
        expected[field] = Decimal(value)
    else:
        expected[field] = value

    # Test all records are ok
    assert record is not None

    for name, expected_value in expected.items():
        assert record[name] == expected_value

    assert record["household_id"] == UUID(created_household["household_id"])
    assert record["fooditem_id"] == UUID(created_food_storage["fooditem_id"])
    assert record["unit"] == "g"
    assert record["allocated_quantity"] == Decimal("200.00")
    assert record["status"] == "AVAILABLE"
    
@pytest.mark.parametrize(
    "quantity, remaining_quantity",
    [
        ("100.00", "-100.00"),
        ("0.00", "-200.00")
    ]
)
async def test_update_food_storage_below_allocated_quantity(
    client,
    db_connection,
    authenticated_user,
    created_household,
    created_food_storage,
    created_food_allocation,
    quantity,
    remaining_quantity
):
    """
    Test
    1. Actual stock can be corrected below the allocated quantity
    2. Existing allocations are preserved
    3. Availability reports the resulting shortage
    4. Zero stock does not automatically change the storage status
    """

    household_id = created_household["household_id"]
    storage_id = UUID(created_food_storage["storage_id"])

    response = await client.patch(
        f"/households/{household_id}/food/storage/{storage_id}",
        headers = {"Authorization": f"Bearer {authenticated_user['token']}"},
        json = { "current_quantity": quantity }
    )

    assert response.status_code == 200

    storage = await db_connection.fetchrow(
        "SELECT * FROM food_storage WHERE storage_id = $1",
        storage_id
    )

    allocation = await db_connection.fetchrow(
        "SELECT * FROM food_allocations WHERE allocation_id = $1",
        UUID(created_food_allocation["allocation_id"])
    )

    # Test of current quantity and allocated quantity is correct
    assert storage["current_quantity"] == Decimal(quantity)
    assert storage["allocated_quantity"] == Decimal("200.00")
    assert storage["status"] == "AVAILABLE"
    assert allocation["allocated_quantity"] == Decimal("200.00")
    assert allocation["status"] == "ACTIVE"

    response = await client.get(
        f"/households/{household_id}/food/storage/{storage_id}/availability",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" }
    )

    assert response.status_code == 200
    assert Decimal(response.json()["remaining_quantity"]) == Decimal(remaining_quantity)

async def test_active_member_can_update_food_storage(
    client,
    db_connection,
    another_user,
    created_household,
    created_food_storage
):
    """
    Test
    1. An active household member can update shared food storage
    """

    household_id = UUID(created_household["household_id"])
    storage_id = UUID(created_food_storage["storage_id"])

    await db_connection.execute(
        """
        INSERT INTO household_memberships (household_id, user_id, role, status)
            VALUES ($1, $2, 'MEMBER', 'ACTIVE')
        """,
        household_id,
        another_user["user_id"]
    )

    response = await client.patch(
        f"/households/{household_id}/food/storage/{storage_id}",
        headers = { "Authorization": f"Bearer {another_user['token']}" },
        json = { "storage_location": "Freezer" }
    )

    assert response.status_code == 200

    location = await db_connection.fetchval(
        "SELECT storage_location FROM food_storage WHERE storage_id = $1",
        storage_id
    )

    assert location == "Freezer"

@pytest.mark.parametrize("storage_status", ["CONSUMED", "DISCARDED"])
async def test_update_food_storage_requires_available_status(
    client,
    db_connection,
    authenticated_user,
    created_household,
    created_food_storage,
    storage_status
):
    """
    Test
    1. Consumed and discarded storage cannot be updated
    2. Rejected requests leave the storage record unchanged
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

    before = await db_connection.fetchrow(
        "SELECT * FROM food_storage WHERE storage_id = $1",
        storage_id
    )

    response = await client.patch(
        f"/households/{created_household['household_id']}"
        f"/food/storage/{storage_id}",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" },
        json = { "storage_location": "Freezer" }
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "Food storage is not available"

    after = await db_connection.fetchrow(
        "SELECT * FROM food_storage WHERE storage_id = $1",
        storage_id
    )

    assert after == before
    
@pytest.mark.parametrize("storage_case", ["missing", "another_household"])
async def test_update_food_storage_not_found(
    client,
    db_connection,
    another_user,
    another_household,
    created_food_storage,
    storage_case
):
    """
    Test
    1. Missing storage returns 404
    2. Another household's storage cannot be updated
    3. Existing storage remains unchanged
    """

    existing_storage_id = UUID(created_food_storage["storage_id"])
    requested_storage_id = uuid4()

    if storage_case == "another_household":
        requested_storage_id = existing_storage_id

    before = await db_connection.fetchrow(
        "SELECT * FROM food_storage WHERE storage_id = $1",
        existing_storage_id
    )

    response = await client.patch(
        f"/households/{another_household['household_id']}"
        f"/food/storage/{requested_storage_id}",
        headers = { "Authorization": f"Bearer {another_user['token']}" },
        json = { "storage_location": "Freezer" }
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Food storage not found"

    after = await db_connection.fetchrow(
        "SELECT * FROM food_storage WHERE storage_id = $1",
        existing_storage_id
    )

    assert after == before

# Food history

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

# Unplanned food storage

@pytest.mark.parametrize(
    "current_quantity, allocated_quantity, storage_status, included",
    [
        ("500.25", "0.00", "AVAILABLE", True),
        ("500.25", "200.00", "AVAILABLE", True),
        ("500.25", "500.25", "AVAILABLE", False),
        ("100.00", "200.00", "AVAILABLE", False),
        ("0.00", "0.00", "AVAILABLE", False),
        ("0.00", "0.00", "CONSUMED", False),
        ("0.00", "0.00", "DISCARDED", False)
    ]
)
async def test_get_unplanned_food_storage(
    client,
    db_connection,
    authenticated_user,
    created_household,
    created_meal,
    created_food_storage,
    current_quantity,
    allocated_quantity,
    storage_status,
    included
):
    """
    Test
    1. Available storage with positive unallocated quantity is listed
    2. Fully allocated, overallocated and zero stock are excluded
    3. Consumed and discarded storage are excluded
    4. Listed storage includes quantity and food state information
    """

    household_id = created_household["household_id"]
    storage_id = UUID(created_food_storage["storage_id"])

    if Decimal(allocated_quantity) > 0:

        response = await client.post(
            f"/households/{household_id}"
            f"/meals/{created_meal['meal_id']}/allocations",
            headers = { "Authorization": f"Bearer {authenticated_user['token']}" },
            json = {
                "storage_id": str(storage_id),
                "allocated_quantity": allocated_quantity
            }
        )

        assert response.status_code == 201

    await db_connection.execute(
        """
        UPDATE food_storage
        SET current_quantity = $1::numeric, status = $2, is_leftover = TRUE
        WHERE storage_id = $3
        """,
        Decimal(current_quantity),
        storage_status,
        storage_id
    )

    response = await client.get(
        f"/households/{household_id}/food/storage/unplanned",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" }
    )

    assert response.status_code == 200

    body = response.json()

    if included:

        assert len(body) == 1

        item = body[0]

        assert item["storage_id"] == str(storage_id)
        assert item["household_id"] == household_id
        assert Decimal(item["current_quantity"]) == Decimal(current_quantity)
        assert Decimal(item["allocated_quantity"]) == Decimal(allocated_quantity)
        assert Decimal(item["remaining_quantity"]) == (
            Decimal(current_quantity) - Decimal(allocated_quantity)
        )
        assert item["unit"] == "g"
        assert item["is_opened"] is True
        assert item["is_leftover"] is True
        assert item["food_state"] == "RAW"

    else:

        assert body == []
        
async def test_unplanned_food_storage_excludes_other_households(
    client,
    another_user,
    another_household,
    created_food_storage
):
    """
    Test
    1. Another household's unallocated storage is excluded
    2. A household without storage receives an empty list
    """

    response = await client.get(
        f"/households/{another_household['household_id']}"
        f"/food/storage/unplanned",
        headers = { "Authorization": f"Bearer {another_user['token']}" }
    )

    assert response.status_code == 200
    assert response.json() == []
    
@pytest.mark.parametrize("membership_status", [None, "INACTIVE"])
@pytest.mark.parametrize("operation", ["update", "list_unplanned"])
async def test_food_updates_without_active_membership(
    client,
    db_connection,
    another_user,
    created_household,
    created_food_storage,
    membership_status,
    operation
):
    """
    Test
    1. Non-members and inactive members cannot update storage or read unplanned food
    2. Rejected requests leave storage unchanged
    """

    household_id = UUID(created_household["household_id"])
    storage_id = UUID(created_food_storage["storage_id"])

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

    before = await db_connection.fetchrow(
        "SELECT * FROM food_storage WHERE storage_id = $1",
        storage_id
    )

    if operation == "update":
        response = await client.patch(
            f"/households/{household_id}/food/storage/{storage_id}",
            headers = { "Authorization": f"Bearer {another_user['token']}" },
            json = { "storage_location": "Freezer" }
        )
    else:
        response = await client.get(
            f"/households/{household_id}/food/storage/unplanned",
            headers = { "Authorization": f"Bearer {another_user['token']}" }
        )

    assert response.status_code == 403
    assert response.json()["detail"] == "Active household membership required"

    after = await db_connection.fetchrow(
        "SELECT * FROM food_storage WHERE storage_id = $1",
        storage_id
    )

    assert after == before
    
@pytest.mark.parametrize("token", [None, "invalid-token"])
@pytest.mark.parametrize("operation", ["update", "list_unplanned"])
async def test_food_updates_require_authentication(
    client,
    db_connection,
    created_household,
    created_food_storage,
    token,
    operation
):
    """
    Test
    1. Missing and invalid tokens cannot update storage or read unplanned food
    2. Rejected requests leave storage unchanged
    """

    household_id = created_household["household_id"]
    storage_id = UUID(created_food_storage["storage_id"])
    headers = {}

    if token is not None:
        headers["Authorization"] = f"Bearer {token}"

    before = await db_connection.fetchrow(
        "SELECT * FROM food_storage WHERE storage_id = $1",
        storage_id
    )

    if operation == "update":
        response = await client.patch(
            f"/households/{household_id}/food/storage/{storage_id}",
            headers = headers,
            json = { "storage_location": "Freezer" }
        )
    else:
        response = await client.get(
            f"/households/{household_id}/food/storage/unplanned",
            headers = headers
        )

    assert response.status_code == 401

    after = await db_connection.fetchrow(
        "SELECT * FROM food_storage WHERE storage_id = $1",
        storage_id
    )

    assert after == before

# Food items and storage retrieval

@pytest.mark.parametrize("membership_status", [None, "INACTIVE"])
@pytest.mark.parametrize(
    "operation",
    ["list_items", "list_storage", "get_storage"]
)
async def test_read_food_without_active_membership(
    client,
    db_connection,
    created_household,
    another_user,
    created_food_storage,
    membership_status,
    operation
):
    """
    Test
    1. Non-members and inactive members cannot list household food items
    2. Non-members and inactive members cannot list household food storage
    3. Non-members and inactive members cannot retrieve an individual storage record
    """

    household_id = UUID(created_household["household_id"])

    # For non-members, do not create a membership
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

    # Select applicable endpoint to test

    if operation == "list_items":
        url = f"/households/{household_id}/food/items"
    elif operation == "list_storage":
        url = f"/households/{household_id}/food/storage"
    else:
        url = f"/households/{household_id}/food/storage/{created_food_storage["storage_id"]}"

    response = await client.get(
        url,
        headers = { "Authorization": f"Bearer {another_user['token']}" }
    )

    assert response.status_code == 403, response.text
    assert response.json()["detail"] == "Active household membership required"

# Household isolation

async def test_food_storage_is_scoped_to_the_requested_household(
    client,
    db_connection,
    authenticated_user,
    created_food_storage,
    another_household
):
    """
    Test
    1. A user can belong to both households
    2. One household's storage is not listed under another household
    3. A storage ID cannot be retrieved through another household's URL
    """

    another_household_id = UUID(another_household["household_id"])
    storage_id = created_food_storage["storage_id"]

    # Give the same user active membership in another household
    await db_connection.execute(
        """
        INSERT INTO household_memberships (household_id, user_id, role, status)
        VALUES ($1, $2, 'MEMBER', 'ACTIVE')
        """,
        another_household_id,
        authenticated_user["user_id"]
    )

    response = await client.get(
        f"/households/{another_household_id}/food/storage",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" }
    )

    assert response.status_code == 200, response.text
    assert response.json() == []

    response = await client.get(
        f"/households/{another_household_id}/food/storage/{storage_id}",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" }
    )

    assert response.status_code == 404, response.text
    assert response.json()["detail"] == "Food storage not found"

# Unavailable food items and storage

@pytest.mark.parametrize("item_case", ["missing", "another_household"])
async def test_create_storage_rejects_unavailable_food_item(
    client,
    db_connection,
    authenticated_user,
    created_household,
    storage_data,
    another_household_food_item,
    item_case
):
    """
    Test
    1. A missing food item cannot be used to create storage
    2. Another household's private food item cannot be used
    3. Rejected requests do not create storage records
    """

    if item_case == "missing":
        fooditem_id = str(uuid4())
    else:
        fooditem_id = another_household_food_item["fooditem_id"]

    count_before = await db_connection.fetchval(
        "SELECT COUNT(*) FROM food_storage"
    )

    data = storage_data.copy()
    data["fooditem_id"] = fooditem_id

    response = await client.post(
        f"/households/{created_household['household_id']}/food/storage",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" },
        json = data
    )

    assert response.status_code == 404, response.text
    assert response.json()["detail"] == "Food item not found"

    assert await db_connection.fetchval(
        "SELECT COUNT(*) FROM food_storage"
    ) == count_before

async def test_get_food_storage_not_found(
    client,
    authenticated_user,
    created_household
):
    """
    Test
    1. Reading a storage record that does not exist returns 404
    """

    response = await client.get(
        f"/households/{created_household['household_id']}/food/storage/{uuid4()}",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" }
    )

    assert response.status_code == 404, response.text
    assert response.json()["detail"] == "Food storage not found"


# Authentication

@pytest.mark.parametrize("token", [None, "invalid-token"])
@pytest.mark.parametrize("resource", ["items", "storage"])
async def test_create_food_requires_authentication(
    client,
    db_connection,
    created_household,
    storage_data,
    token,
    resource
):
    """
    Test
    1. Missing or invalid tokens cannot create food items or storage
    2. Rejected requests do not add visible food items
    3. Rejected requests do not create storage records
    """

    household_id = UUID(created_household["household_id"])

    items_before = await food_items.get_visible_food_items_by_household_id(
        db_connection,
        household_id
    )

    count_before = await db_connection.fetchval(
        "SELECT COUNT(*) FROM food_storage"
    )

    headers = {}

    if token is not None:
        headers["Authorization"] = f"Bearer {token}"

    if resource == "storage":
        data = storage_data
    else:
        data = {
            "name": "Unauthorized food",
            "category": None,
            "default_unit": "g"
        }

    response = await client.post(
        f"/households/{created_household['household_id']}/food/{resource}",
        headers = headers,
        json = data
    )

    assert response.status_code == 401, response.text

    items_after = await food_items.get_visible_food_items_by_household_id(
        db_connection,
        household_id
    )
    
    # Compare before and after

    item_ids_before = {
        record["fooditem_id"]
        for record in items_before
    }

    item_ids_after = {
        record["fooditem_id"]
        for record in items_after
    }

    assert item_ids_after == item_ids_before

    assert await db_connection.fetchval(
        "SELECT COUNT(*) FROM food_storage"
    ) == count_before