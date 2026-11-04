from uuid import UUID

import pytest

from app.schemas.households.households import HouseholdResponse
from tests.integration.fixtures.types import AuthenticatedUser

# Add @pytest.mark.anyio to all tests for async
pytestmark = pytest.mark.anyio

# Read

async def test_owner_lists_sent_invitations(
    client,
    authenticated_user: AuthenticatedUser,
    another_user: AuthenticatedUser,
    created_household: HouseholdResponse
):
    """
    Test
    1. The owner sees each invitation the household sent
    2. Each invitation shows who it was for and that it is still pending
    """

    path = f"/households/{created_household.household_id}/invitations"

    created = await client.post(path, headers = authenticated_user.headers, json = {"email": "another@northumbria.ac.uk", "expires_in_days": 7})
    assert created.status_code == 201, created.text

    response = await client.get(path, headers = authenticated_user.headers)

    assert response.status_code == 200, response.text

    body = response.json()

    assert len(body) == 1
    assert body[0]["invitation_id"] == created.json()["invitation_id"]
    assert body[0]["invitee_email"] == "another@northumbria.ac.uk"
    assert body[0]["invitee_name"] == "Another Member"
    assert body[0]["status"] == "PENDING"

async def test_expired_invitation_reads_as_expired(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
    another_user: AuthenticatedUser,
    created_household: HouseholdResponse
):
    """
    Test
    1. A pending invitation past its expiry is listed as expired
    """

    path = f"/households/{created_household.household_id}/invitations"

    created = await client.post(path, headers = authenticated_user.headers, json = {"email": "another@northumbria.ac.uk", "expires_in_days": 1})
    assert created.status_code == 201, created.text

    await db_connection.execute(
        "UPDATE household_invitations SET expires_at = CURRENT_TIMESTAMP - INTERVAL '1 minute' WHERE invitation_id = $1",
        UUID(created.json()["invitation_id"])
    )

    response = await client.get(path, headers = authenticated_user.headers)

    assert response.status_code == 200, response.text
    assert response.json()[0]["status"] == "EXPIRED"

async def test_members_cannot_list_sent_invitations(
    client,
    db_connection,
    another_user: AuthenticatedUser,
    created_household: HouseholdResponse
):
    """
    Test
    1. A member who is not the owner cannot see the household's invitations
    """

    await db_connection.execute(
        "INSERT INTO household_memberships (household_id, user_id, role, status) VALUES ($1, $2, 'MEMBER', 'ACTIVE')",
        created_household.household_id,
        another_user.user_id
    )

    response = await client.get(
        f"/households/{created_household.household_id}/invitations",
        headers = another_user.headers
    )

    assert response.status_code == 403, response.text

async def test_members_see_who_belongs_to_the_household(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
    another_user: AuthenticatedUser,
    created_household: HouseholdResponse
):
    """
    Test
    1. Any active member can list the household's members, owner first
    2. People outside the household cannot
    """

    path = f"/households/{created_household.household_id}/members"

    outsider = await client.get(path, headers = another_user.headers)

    assert outsider.status_code == 403, outsider.text

    await db_connection.execute(
        "INSERT INTO household_memberships (household_id, user_id, role, status) VALUES ($1, $2, 'MEMBER', 'ACTIVE')",
        created_household.household_id,
        another_user.user_id
    )

    response = await client.get(path, headers = another_user.headers)

    assert response.status_code == 200, response.text
    assert [(member["display_name"], member["role"]) for member in response.json()] == [("Noel", "OWNER"), ("Another Member", "MEMBER")]
