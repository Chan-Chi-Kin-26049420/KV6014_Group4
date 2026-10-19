from unittest.mock import AsyncMock
from uuid import UUID, uuid4

import pytest

from app.repositories.households import memberships

# Add @pytest.mark.anyio to all tests for async
pytestmark = pytest.mark.anyio

# Fixtures

@pytest.fixture
async def authenticated_user(client):

    data = {
        "email": "noel@northumbria.ac.uk",
        "display_name": "Noel",
        "password": "Test123!"
    }

    response = await client.post(
        "/auth/register",
        json = data
    )

    assert response.status_code == 201, response.text

    user = response.json()

    response = await client.post(
        "/auth/login",
        data = {
            "username": data["email"],
            "password": data["password"]
        }
    )

    assert response.status_code == 200, response.text

    return {
        "user_id": UUID(user["user_id"]),
        "token": response.json()["access_token"]
    }
    
@pytest.fixture
async def another_user(client):

    data = {
        "email": "another@northumbria.ac.uk",
        "display_name": "Another Member",
        "password": "Test123!"
    }

    response = await client.post("/auth/register", json = data)

    assert response.status_code == 201, response.text

    user = response.json()

    response = await client.post(
        "/auth/login",
        data = {
            "username": data["email"],
            "password": data["password"]
        }
    )

    assert response.status_code == 200, response.text

    return {
        "user_id": UUID(user["user_id"]),
        "token": response.json()["access_token"]
    }
    
@pytest.fixture
async def created_household(client, authenticated_user):

    response = await client.post(
        "/households",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" },
        json = {"display_name": "Noel's Household"}
    )

    assert response.status_code == 201, response.text

    return response.json()

# Household creation

async def test_create_household(
    client,
    db_connection,
    authenticated_user
):
    """
    Test
    1. Creating a household saves its information
    2. The authenticated user becomes its active owner
    """

    response = await client.post(
        "/households",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}"},
        json = { "display_name": "Noel's Household" }
    )

    # Test if household is created
    assert response.status_code == 201, response.text

    body = response.json()
    household_id = UUID(body["household_id"])

    household = await db_connection.fetchrow(
        "SELECT * FROM households WHERE household_id = $1",
        household_id
    )

    # Test the data stored in database using the household_id returned
    assert household is not None
    assert household["display_name"] == "Noel's Household"
    assert body["display_name"] == household["display_name"]
    assert body["created_at"]
    assert body["updated_at"]

    records = await db_connection.fetch(
        """
        SELECT *
        FROM household_memberships
        WHERE household_id = $1
        """,
        household_id
    )

    assert len(records) == 1
    assert records[0]["user_id"] == authenticated_user["user_id"]
    assert records[0]["role"] == "OWNER"
    assert records[0]["status"] == "ACTIVE"

@pytest.mark.parametrize("token", [None, "invalid-token"])
async def test_create_household_requires_authentication(
    client,
    db_connection,
    token
):
    """
    Test
    1. Missing or invalid tokens cannot create a household
    2. Rejected requests do not create database records
    """

    headers = {}

    if token is not None:
        headers["Authorization"] = f"Bearer {token}"

    response = await client.post(
        "/households",
        headers = headers,
        json = { "display_name": "Noel's Household" }
    )

    assert response.status_code == 401

    assert await db_connection.fetchval(
        "SELECT COUNT(*) FROM households"
    ) == 0

    assert await db_connection.fetchval(
        "SELECT COUNT(*) FROM household_memberships"
    ) == 0

async def test_create_household_cannot_supply_user_id(
    client,
    db_connection,
    authenticated_user
):
    """
    Test
    1. The request cannot specify another user as the owner
    2. The rejected request does not create a household
    """

    response = await client.post(
        "/households",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" },
        json = {
            "display_name": "Noel's Household",
            "user_id": str(uuid4())
        }
    )

    assert response.status_code == 422

    assert any(
        detail["loc"] == ["body", "user_id"] and detail["type"] == "extra_forbidden"
        for detail in response.json()["detail"]
    )

    assert await db_connection.fetchval(
        "SELECT COUNT(*) FROM households"
    ) == 0
    
# Transaction rollback

async def test_create_household_rolls_back_when_membership_fails(
    client,
    db_connection,
    authenticated_user,
    monkeypatch
):
    """
    Test
    1. The household is inserted before membership creation
    2. Failed membership creation rolls back the household
    """

    async def fail_create_membership(*args, **kwargs):

        assert await db_connection.fetchval(
            "SELECT COUNT(*) FROM households"
        ) == 1

        raise RuntimeError("Simulated failure for membership creation")

    failed_create = AsyncMock(
        side_effect = fail_create_membership
    )

    # Replace create_membership with failed_create
    monkeypatch.setattr(
        memberships,
        "create_membership",
        failed_create
    )

    with pytest.raises(
        RuntimeError,
        match = "Simulated failure for membership creation"
    ):

        await client.post(
            "/households",
            headers = { "Authorization": f"Bearer {authenticated_user['token']}" },
            json = { "display_name": "Noel's Household" }
        )

    failed_create.assert_awaited_once()

    assert await db_connection.fetchval(
        "SELECT COUNT(*) FROM households"
    ) == 0

    assert await db_connection.fetchval(
        "SELECT COUNT(*) FROM household_memberships"
    ) == 0

# Update household

async def test_update_household(
    client,
    db_connection,
    authenticated_user,
    created_household
):
    """
    Test
    1. An active owner can update the household's name
    2. The response and database contain the updated name
    """

    household_id = UUID(created_household["household_id"])

    response = await client.patch(
        f"/households/{household_id}",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" },
        json = {"display_name": "Updated Household"}
    )

    assert response.status_code == 200, response.text

    body = response.json()

    assert body["household_id"] == str(household_id)
    assert body["display_name"] == "Updated Household"

    record = await db_connection.fetchrow(
        "SELECT * FROM households WHERE household_id = $1",
        household_id
    )

    assert record is not None
    assert record["display_name"] == "Updated Household"

@pytest.mark.parametrize(
    "case",
    ["member", "non_member", "inactive_owner"]
)
async def test_update_household_requires_active_owner(
    client,
    db_connection,
    created_household,
    another_user,
    case
):
    """
    Test
    1. Another user without active owner permission cannot update the household
    2. A rejected update does not change the household's name
    """

    household_id = UUID(created_household["household_id"])

    # Prepare the other user's membership
    
    if case == "member":

        await db_connection.execute(
            """
            INSERT INTO household_memberships (household_id, user_id, role, status)
            VALUES ($1, $2, 'MEMBER', 'ACTIVE')
            """,
            household_id,
            another_user["user_id"]
        )

    elif case == "inactive_owner":

        await db_connection.execute(
            """
            INSERT INTO household_memberships (household_id, user_id, role, status)
            VALUES ($1, $2, 'OWNER', 'INACTIVE')
            """,
            household_id,
            another_user["user_id"]
        )

    # For non_member, do not create a membership

    response = await client.patch(
        f"/households/{household_id}",
        headers = { "Authorization": f"Bearer {another_user['token']}" },
        json = {"display_name": "Unauthorized Update"}
    )

    assert response.status_code == 403, response.text

    display_name = await db_connection.fetchval(
        "SELECT display_name FROM households WHERE household_id = $1",
        household_id
    )

    assert display_name == created_household["display_name"]

async def test_update_household_not_found(
    client,
    authenticated_user
):
    """
    Test
    1. Updating a household that does not exist returns 404
    """

    response = await client.patch(
        f"/households/{uuid4()}",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" },
        json = {"display_name": "Updated Household"}
    )

    assert response.status_code == 404, response.text
    assert response.json()["detail"] == "Household not found"

@pytest.mark.parametrize("token", [None, "invalid-token"])
async def test_update_household_requires_authentication(
    client,
    db_connection,
    created_household,
    token
):
    """
    Test
    1. Missing or invalid tokens cannot update a household
    2. A rejected update does not change the household's name
    """

    household_id = UUID(created_household["household_id"])
    headers = {}

    if token is not None:
        headers["Authorization"] = f"Bearer {token}"

    response = await client.patch(
        f"/households/{household_id}",
        headers = headers,
        json = {"display_name": "Unauthorized Update"}
    )

    assert response.status_code == 401, response.text

    display_name = await db_connection.fetchval(
        "SELECT display_name FROM households WHERE household_id = $1",
        household_id
    )

    assert display_name == created_household["display_name"]
