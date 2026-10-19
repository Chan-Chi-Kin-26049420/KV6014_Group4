from decimal import Decimal
from uuid import UUID, uuid4

import pytest

from app.repositories.food import food_items

# Add @pytest.mark.anyio to all tests for async
pytestmark = pytest.mark.anyio

# Fixtures

@pytest.fixture
async def created_food_item(client, authenticated_user, created_household):

    data = {
        "name": "Household rice",
        "category": "Grains",
        "default_unit": "g"
    }

    response = await client.post(
        f"/households/{created_household['household_id']}/food/items",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" },
        json = data
    )

    assert response.status_code == 201, response.text

    return response.json()

@pytest.fixture
def storage_data(created_food_item):

    return {
        "fooditem_id": created_food_item["fooditem_id"],
        "current_quantity": "500.25",
        "unit": "g",
        "is_opened": True,
        "food_state": "RAW",
        "is_leftover": False,
        "storage_location": "Fridge"
    }

@pytest.fixture
async def created_food_storage(
    client,
    authenticated_user,
    created_household,
    storage_data
):

    response = await client.post(
        f"/households/{created_household['household_id']}/food/storage",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" },
        json = storage_data
    )

    assert response.status_code == 201, response.text

    return response.json()

@pytest.fixture
async def another_household_food_item(
    client,
    another_user,
    another_household
):

    household_id = another_household["household_id"]

    data = {
        "name": "Other household rice",
        "category": "Grains",
        "default_unit": "g"
    }

    response = await client.post(
        f"/households/{household_id}/food/items",
        headers = { "Authorization": f"Bearer {another_user['token']}" },
        json = data
    )

    assert response.status_code == 201, response.text

    return response.json()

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