from uuid import UUID, uuid4

import pytest

from app.repositories.food import items as food_items

# Add @pytest.mark.anyio to all tests for async
pytestmark = pytest.mark.anyio

# Create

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

# Read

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

# Read and Update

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

@pytest.mark.parametrize("token", [None, "invalid-token"])
@pytest.mark.parametrize("action", ["consume", "discard", "history"])
async def test_food_history_actions_require_authentication(
    client,
    created_household,
    created_food_storage,
    token,
    action
):
    """
    Test
    1. Consumption, disposal and history require a valid login token
    """

    household_id = created_household["household_id"]
    storage_id = created_food_storage["storage_id"]

    headers = {}

    if token is not None:
        headers["Authorization"] = f"Bearer {token}"

    if action == "history":
        response = await client.get(
            f"/households/{household_id}/food/storage/{storage_id}/history",
            headers = headers
        )

    else:

        response = await client.post(
            f"/households/{household_id}/food/storage/{storage_id}/{action}",
            headers = headers,
            json = { "quantity": "1.00" }
        )

    assert response.status_code == 401

@pytest.mark.parametrize("membership_status", [None, "INACTIVE"])
@pytest.mark.parametrize("action", ["consume", "discard", "history"])
async def test_food_history_actions_require_active_membership(
    client,
    db_connection,
    another_user,
    created_household,
    created_food_storage,
    membership_status,
    action
):
    """
    Test
    1. Non-members and inactive members cannot reduce stock or read history
    """

    household_id = UUID(created_household["household_id"])
    storage_id = created_food_storage["storage_id"]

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

    headers = {
        "Authorization": f"Bearer {another_user['token']}"
    }

    if action == "history":

        response = await client.get(
            f"/households/{household_id}/food/storage/{storage_id}/history",
            headers = headers
        )

    else:

        response = await client.post(
            f"/households/{household_id}/food/storage/{storage_id}/{action}",
            headers = headers,
            json = { "quantity": "1.00" }
        )

    assert response.status_code == 403
    assert response.json()["detail"] == "Active household membership required"

@pytest.mark.parametrize("action", ["consume", "discard", "history"])
@pytest.mark.parametrize("storage_case", ["missing", "another_household"])
async def test_food_history_actions_reject_inaccessible_storage(
    client,
    authenticated_user,
    another_user,
    created_household,
    another_household,
    created_food_storage,
    action,
    storage_case
):
    """
    Test
    1. Missing storage returns 404
    2. Membership in another household does not grant access to this storage
    """

    if storage_case == "missing":

        household_id = created_household["household_id"]
        storage_id = uuid4()
        user = authenticated_user

    else:

        household_id = another_household["household_id"]
        storage_id = created_food_storage["storage_id"]
        user = another_user

    headers = {
        "Authorization": f"Bearer {user['token']}"
    }

    if action == "history":

        response = await client.get(
            f"/households/{household_id}/food/storage/{storage_id}/history",
            headers = headers
        )

    else:

        response = await client.post(
            f"/households/{household_id}/food/storage/{storage_id}/{action}",
            headers = headers,
            json = { "quantity": "1.00" }
        )

    assert response.status_code == 404
    assert response.json()["detail"] == "Food storage not found"
