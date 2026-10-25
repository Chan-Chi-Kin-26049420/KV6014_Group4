from decimal import Decimal
from uuid import UUID, uuid4

import pytest

from app.repositories.food import items as food_items

# Add @pytest.mark.anyio to all tests for async
pytestmark = pytest.mark.anyio

# Create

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
    3. The database contains the supplied information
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

    storage_id = UUID(response.json()["storage_id"])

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

# Read

async def test_get_food_storage_by_storage_id(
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

# Update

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
