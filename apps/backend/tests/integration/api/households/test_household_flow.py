from unittest.mock import AsyncMock
from uuid import UUID, uuid4

import pytest

from app.repositories.households import memberships
from app.schemas.households.households import HouseholdResponse
from tests.integration.fixtures.types import AuthenticatedUser

# Add @pytest.mark.anyio to all tests for async
pytestmark = pytest.mark.anyio

# Create

async def test_create_household(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser
):
    """
    Test
    1. Creating a household saves its information
    2. The authenticated user becomes its active owner
    """

    response = await client.post(
        "/households",
        headers = authenticated_user.headers,
        json = { "display_name": "Noel's Household" }
    )

    # Test if household is created
    assert response.status_code == 201, response.text

    household_id = UUID(response.json()["household_id"])

    household = await db_connection.fetchrow(
        "SELECT * FROM households WHERE household_id = $1",
        household_id
    )

    # Test the data stored in database using the household_id returned
    assert household is not None
    assert household["display_name"] == "Noel's Household"
    assert household["created_at"] is not None
    assert household["updated_at"] is not None

    records = await db_connection.fetch(
        """
        SELECT *
        FROM household_memberships
        WHERE household_id = $1
        """,
        household_id
    )

    assert len(records) == 1
    assert records[0]["user_id"] == authenticated_user.user_id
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
    authenticated_user: AuthenticatedUser
):
    """
    Test
    1. The request cannot specify another user as the owner
    2. The rejected request does not create a household
    """

    response = await client.post(
        "/households",
        headers = authenticated_user.headers,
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
    
# Creation rollback

async def test_create_household_rolls_back_when_membership_fails(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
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
            headers = authenticated_user.headers,
            json = { "display_name": "Noel's Household" }
        )

    failed_create.assert_awaited_once()

    assert await db_connection.fetchval(
        "SELECT COUNT(*) FROM households"
    ) == 0

    assert await db_connection.fetchval(
        "SELECT COUNT(*) FROM household_memberships"
    ) == 0

# Update

async def test_update_household(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse
):
    """
    Test
    1. An active owner can update the household's name
    2. The database contains the updated name
    """

    household_id = created_household.household_id

    response = await client.patch(
        f"/households/{household_id}",
        headers = authenticated_user.headers,
        json = {"display_name": "Updated Household"}
    )

    assert response.status_code == 200, response.text

    record = await db_connection.fetchrow(
        "SELECT * FROM households WHERE household_id = $1",
        household_id
    )

    assert record is not None
    assert record["display_name"] == "Updated Household"

@pytest.mark.parametrize("token", [None, "invalid-token"])
async def test_update_household_requires_authentication(
    client,
    db_connection,
    created_household: HouseholdResponse,
    token
):
    """
    Test
    1. Missing or invalid tokens cannot update a household
    2. A rejected update does not change the household's name
    """

    household_id = created_household.household_id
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

    assert display_name == created_household.display_name

@pytest.mark.parametrize(
    "case",
    ["member", "non_member", "inactive_owner"]
)
async def test_update_household_requires_active_owner(
    client,
    db_connection,
    created_household: HouseholdResponse,
    another_user: AuthenticatedUser,
    case
):
    """
    Test
    1. Another user without active owner permission cannot update the household
    2. A rejected update does not change the household's name
    """

    household_id = created_household.household_id

    # Prepare the other user's membership
    
    if case == "member":

        await db_connection.execute(
            """
            INSERT INTO household_memberships (household_id, user_id, role, status)
            VALUES ($1, $2, 'MEMBER', 'ACTIVE')
            """,
            household_id,
            another_user.user_id
        )

    elif case == "inactive_owner":

        await db_connection.execute(
            """
            INSERT INTO household_memberships (household_id, user_id, role, status)
            VALUES ($1, $2, 'OWNER', 'INACTIVE')
            """,
            household_id,
            another_user.user_id
        )

    # For non_member, do not create a membership

    response = await client.patch(
        f"/households/{household_id}",
        headers = another_user.headers,
        json = {"display_name": "Unauthorized Update"}
    )

    assert response.status_code == 403, response.text

    display_name = await db_connection.fetchval(
        "SELECT display_name FROM households WHERE household_id = $1",
        household_id
    )

    assert display_name == created_household.display_name

async def test_update_household_not_found(
    client,
    authenticated_user: AuthenticatedUser
):
    """
    Test
    1. Updating a household that does not exist returns 404
    """

    response = await client.patch(
        f"/households/{uuid4()}",
        headers = authenticated_user.headers,
        json = {"display_name": "Updated Household"}
    )

    assert response.status_code == 404, response.text
    assert response.json()["detail"] == "Household not found"

async def test_household_permissions_follow_selected_household(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    another_household: HouseholdResponse
):
    """
    Test
    1. A user can own one household and be a member of another.
    2. Ownership of the first household does not permit editing the second.
    """

    headers = authenticated_user.headers

    # Add the same user as a member of the second household.
    await db_connection.execute(
        """
        INSERT INTO household_memberships (household_id, user_id, role, status)
        VALUES ($1, $2, 'MEMBER', 'ACTIVE')
        """,
        another_household.household_id,
        authenticated_user.user_id
    )

    # Owner permissions apply only to the household the user owns.
    response = await client.patch(
        f"/households/{created_household.household_id}",
        headers = headers,
        json = {"display_name": "My renamed household"}
    )
    assert response.status_code == 200

    display_name = await db_connection.fetchval(
        "SELECT display_name FROM households WHERE household_id = $1",
        created_household.household_id
    )
    assert display_name == "My renamed household"

    response = await client.patch(
        f"/households/{another_household.household_id}",
        headers = headers,
        json = {"display_name": "Unauthorized update"}
    )
    assert response.status_code == 403

    display_name = await db_connection.fetchval(
        "SELECT display_name FROM households WHERE household_id = $1",
        another_household.household_id
    )
    assert display_name == another_household.display_name

async def test_household_membership_changes_apply_to_next_request(
    client,
    db_connection,
    another_user: AuthenticatedUser,
    created_household: HouseholdResponse
):
    """
    Test
    1. Granting membership allows the next request using the same token.
    2. Revoking membership blocks subsequent requests using that token.
    """

    food_url = f"/households/{created_household.household_id}/food/items"
    headers = another_user.headers

    response = await client.get(food_url, headers = headers)
    assert response.status_code == 403
    assert response.json()["detail"] == "Active household membership required"

    await db_connection.execute(
        """
        INSERT INTO household_memberships (household_id, user_id, role, status)
        VALUES ($1, $2, 'MEMBER', 'ACTIVE')
        """,
        created_household.household_id,
        another_user.user_id
    )

    response = await client.get(food_url, headers = headers)
    assert response.status_code == 200

    await db_connection.execute(
        """
        UPDATE household_memberships
        SET status = 'INACTIVE'
        WHERE household_id = $1 AND user_id = $2
        """,
        created_household.household_id,
        another_user.user_id
    )

    response = await client.get(food_url, headers = headers)
    assert response.status_code == 403
    assert response.json()["detail"] == "Active household membership required"
