from decimal import Decimal
from uuid import UUID, uuid4

import pytest

from app.repositories.food import items as food_items
from app.schemas.households.households import HouseholdResponse
from tests.integration.fixtures.types import AuthenticatedUser

# Add @pytest.mark.anyio to all tests for async
pytestmark = pytest.mark.anyio

# Create

@pytest.mark.parametrize(
    "item_scope, actor",
    [
        ("household", "owner"),
        ("household", "member"),
        ("common", "owner")
    ]
)
async def test_create_food_storage(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
    another_user: AuthenticatedUser,
    created_household: HouseholdResponse,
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

    household_id = created_household.household_id
    user = authenticated_user

    # Prepare another active member when testing member access
    if actor == "member":

        await db_connection.execute(
            """
            INSERT INTO household_memberships (household_id, user_id, role, status)
            VALUES ($1, $2, 'MEMBER', 'ACTIVE')
            """,
            household_id,
            another_user.user_id
        )

        user = another_user

    headers = user.headers
    data = storage_data.copy()

    # Use a common food item when testing the common catalogue

    if item_scope == "common":

        common_food_item = await food_items.create_food_item(
            db_connection,
            scope_household_id = None,
            name = "Shared test grain",
            category = "Grains",
            default_unit = "g"
        )

        data["fooditem_id"] = str(common_food_item["fooditem_id"])

    response = await client.post(
        f"/households/{created_household.household_id}/food/storage",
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

@pytest.mark.parametrize("item_case", ["missing", "another_household"])
async def test_create_storage_rejects_unavailable_food_item(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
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
        f"/households/{created_household.household_id}/food/storage",
        headers = authenticated_user.headers,
        json = data
    )

    assert response.status_code == 404, response.text
    assert response.json()["detail"] == "Food item not found"

    assert await db_connection.fetchval(
        "SELECT COUNT(*) FROM food_storage"
    ) == count_before

# Read

async def test_get_available_food_storage_by_household_id(
    client,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    created_food_storage
):
    """
    Test
    1. An active household member can retrieve available storage
    2. The list contains the newly created storage record with its food item name
    """

    household_id = str(created_household.household_id)

    response = await client.get(
        f"/households/{household_id}/food/storage",
        headers = authenticated_user.headers
    )

    assert response.status_code == 200, response.text

    assert response.json() == [{
        **created_food_storage,
        "household_id": household_id,
        "current_quantity": "500.25",
        "allocated_quantity": "0.00",
        "unit": "g",
        "is_opened": True,
        "food_state": "RAW",
        "is_leftover": False,
        "storage_location": "Fridge",
        "status": "AVAILABLE",
        "name": "Household rice",
        "category": "Grains"
    }]

async def test_food_storage_is_scoped_to_the_requested_household(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
    created_food_storage,
    another_household: HouseholdResponse
):
    """
    Test
    1. A user can belong to both households
    2. One household's storage is not listed under another household
    3. A storage ID cannot be retrieved through another household's URL
    """

    another_household_id = another_household.household_id
    storage_id = created_food_storage["storage_id"]

    # Give the same user active membership in another household
    await db_connection.execute(
        """
        INSERT INTO household_memberships (household_id, user_id, role, status)
        VALUES ($1, $2, 'MEMBER', 'ACTIVE')
        """,
        another_household_id,
        authenticated_user.user_id
    )

    response = await client.get(
        f"/households/{another_household_id}/food/storage",
        headers = authenticated_user.headers
    )

    assert response.status_code == 200, response.text
    assert response.json() == []

    response = await client.get(
        f"/households/{another_household_id}/food/storage/{storage_id}",
        headers = authenticated_user.headers
    )

    assert response.status_code == 404, response.text
    assert response.json()["detail"] == "Food storage not found"

# Update

@pytest.mark.parametrize(
    "field, value, change_type, change_value",
    [
        ("current_quantity", "200.25", "CURRENT_QUANTITY", "-300.00"),
        ("current_quantity", "600.25", "CURRENT_QUANTITY", "100.00"),
        ("is_opened", False, "IS_OPENED", "false"),
        ("food_state", "COOKED", "FOOD_STATE", "COOKED"),
        ("is_leftover", True, "IS_LEFTOVER", "true"),
        ("storage_location", "Freezer", "STORAGE_LOCATION", "Freezer"),
        ("storage_location", None, "STORAGE_LOCATION", None)
    ]
)
async def test_update_food_storage_selected_field(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    created_food_storage,
    created_food_allocation,
    field,
    value,
    change_type,
    change_value
):
    """
    Test
    1. A supplied storage field is updated
    2. Omitted fields retain their existing values
    3. Allocated quantity and food identity remain unchanged
    4. Storage location can be explicitly cleared
    5. Each update creates one history event identifying the field and acting user
    6. Quantity history records the increase or decrease; other fields record the new value
    """

    storage_id = UUID(created_food_storage["storage_id"])

    response = await client.patch(
        f"/households/{created_household.household_id}"
        f"/food/storage/{storage_id}",
        headers = authenticated_user.headers,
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

    assert record is not None

    for name, expected_value in expected.items():
        assert record[name] == expected_value

    assert record["household_id"] == created_household.household_id
    assert record["fooditem_id"] == UUID(created_food_storage["fooditem_id"])
    assert record["unit"] == "g"
    assert record["allocated_quantity"] == Decimal("200.00")
    assert record["status"] == "AVAILABLE"

    history_records = await db_connection.fetch(
        """
        SELECT *
        FROM food_history
        WHERE household_id = $1 AND storage_id = $2 AND event_type = 'UPDATED'
        """,
        created_household.household_id,
        storage_id
    )

    assert len(history_records) == 1

    history = history_records[0]

    assert history["household_id"] == created_household.household_id
    assert history["storage_id"] == storage_id
    assert history["event_type"] == "UPDATED"
    assert history["change_type"] == change_type
    assert history["change_value"] == change_value
    assert history["user_id"] == authenticated_user.user_id
    assert history["shopping_item_id"] is None

async def test_update_food_storage_below_allocated_quantity(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    created_food_storage,
    created_food_allocation
):
    """
    Test
    1. Actual stock can be corrected below the allocated quantity
    2. Existing allocations are preserved
    3. Availability reports the resulting shortage
    """

    quantity = "100.00"
    remaining_quantity = "-100.00"

    household_id = str(created_household.household_id)
    storage_id = UUID(created_food_storage["storage_id"])

    response = await client.patch(
        f"/households/{household_id}/food/storage/{storage_id}",
        headers = authenticated_user.headers,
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
        headers = authenticated_user.headers
    )

    assert response.status_code == 200
    assert Decimal(response.json()["remaining_quantity"]) == Decimal(remaining_quantity)

async def test_update_food_storage_to_zero_uses_it_up(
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
    1. Correcting the amount to 0 marks the food used up
    2. Food kept for a meal is let go, and the meal's history says so
    3. The food is listed as used up
    """

    household_id = str(created_household.household_id)
    storage_id = UUID(created_food_storage["storage_id"])

    response = await client.patch(
        f"/households/{household_id}/food/storage/{storage_id}",
        headers = authenticated_user.headers,
        json = { "current_quantity": "0" }
    )

    assert response.status_code == 200, response.text
    assert response.json()["status"] == "CONSUMED"

    storage = await db_connection.fetchrow("SELECT * FROM food_storage WHERE storage_id = $1", storage_id)
    allocation = await db_connection.fetchrow(
        "SELECT * FROM food_allocations WHERE allocation_id = $1",
        UUID(created_food_allocation["allocation_id"])
    )
    statuses = await db_connection.fetch(
        "SELECT change_value FROM food_history WHERE storage_id = $1 AND change_type = 'STATUS'",
        storage_id
    )
    released = await db_connection.fetchrow(
        "SELECT * FROM meal_changes WHERE meal_id = $1 AND change_type = 'FOOD_RELEASED'",
        UUID(created_meal["meal_id"])
    )

    assert storage["status"] == "CONSUMED"
    assert storage["current_quantity"] == Decimal("0.00")
    assert storage["allocated_quantity"] == Decimal("0.00")
    assert allocation["status"] == "RELEASED"
    assert [record["change_value"] for record in statuses] == ["CONSUMED"]
    assert released is not None

    used_up = await client.get(f"/households/{household_id}/food/used-up", headers = authenticated_user.headers)

    assert used_up.status_code == 200, used_up.text
    assert [food["fooditem_id"] for food in used_up.json()] == [created_food_storage["fooditem_id"]]

# Edge cases

async def test_get_food_storage_by_storage_id(
    client,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    created_food_storage
):
    """
    Test
    1. An active household member can retrieve a storage record
    2. The response contains the correct storage information and food item name
    """

    household_id = str(created_household.household_id)
    storage_id = created_food_storage["storage_id"]

    response = await client.get(
        f"/households/{household_id}/food/storage/{storage_id}",
        headers = authenticated_user.headers
    )

    assert response.status_code == 200, response.text

    body = response.json()

    assert body["storage_id"] == storage_id
    assert body["household_id"] == household_id
    assert body["fooditem_id"] == created_food_storage["fooditem_id"]
    assert body["name"] == "Household rice"
    assert body["category"] == "Grains"
    assert Decimal(body["current_quantity"]) == Decimal("500.25")
    assert Decimal(body["allocated_quantity"]) == Decimal("0.00")
    assert body["unit"] == "g"
    assert body["is_opened"] is True
    assert body["food_state"] == "RAW"
    assert body["is_leftover"] is False
    assert body["storage_location"] == "Fridge"
    assert body["status"] == "AVAILABLE"
    assert body["created_at"] == created_food_storage["created_at"]
    assert body["updated_at"] == created_food_storage["updated_at"]

async def test_get_food_storage_not_found(
    client,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse
):
    """
    Test
    1. Reading a storage record that does not exist returns 404
    """

    response = await client.get(
        f"/households/{created_household.household_id}/food/storage/{uuid4()}",
        headers = authenticated_user.headers
    )

    assert response.status_code == 404, response.text
    assert response.json()["detail"] == "Food storage not found"

async def test_active_member_can_update_food_storage(
    client,
    db_connection,
    another_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    created_food_storage
):
    """
    Test
    1. An active household member can update shared food storage
    """

    household_id = created_household.household_id
    storage_id = UUID(created_food_storage["storage_id"])

    await db_connection.execute(
        """
        INSERT INTO household_memberships (household_id, user_id, role, status)
            VALUES ($1, $2, 'MEMBER', 'ACTIVE')
        """,
        household_id,
        another_user.user_id
    )

    response = await client.patch(
        f"/households/{household_id}/food/storage/{storage_id}",
        headers = another_user.headers,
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
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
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
        f"/households/{created_household.household_id}"
        f"/food/storage/{storage_id}",
        headers = authenticated_user.headers,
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
    another_user: AuthenticatedUser,
    another_household: HouseholdResponse,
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
        f"/households/{another_household.household_id}"
        f"/food/storage/{requested_storage_id}",
        headers = another_user.headers,
        json = { "storage_location": "Freezer" }
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Food storage not found"

    after = await db_connection.fetchrow(
        "SELECT * FROM food_storage WHERE storage_id = $1",
        existing_storage_id
    )

    assert after == before
