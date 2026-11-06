from datetime import datetime, timedelta, timezone
from uuid import UUID

import pytest

from app.schemas.households.households import HouseholdResponse
from tests.integration.fixtures.types import AuthenticatedUser

# Add @pytest.mark.anyio to all tests for async
pytestmark = pytest.mark.anyio

async def invite(client, owner: AuthenticatedUser, household: HouseholdResponse, days: int = 7):

    return await client.post(
        f"/households/{household.household_id}/invitations",
        headers = owner.headers,
        json = {"email": "another@northumbria.ac.uk", "expires_in_days": days}
    )

async def expire_in(db_connection, invitation_id: str, interval: str) -> None:

    await db_connection.execute(
        f"UPDATE household_invitations SET expires_at = CURRENT_TIMESTAMP + INTERVAL '{interval}' WHERE invitation_id = $1",
        UUID(invitation_id)
    )

async def accept(client, user: AuthenticatedUser, invitation_id: str):

    return await client.post(f"/users/me/invitations/{invitation_id}/accept", headers = user.headers)

# Create

@pytest.mark.parametrize("days, status", [(0, 422), (7, 201), (31, 422)])
async def test_invitation_duration_limits(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
    another_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    days,
    status
):
    """
    Test
    1. Invitations last from 1 to 30 days; other lengths are refused
    2. The expiry is set that many days from now
    """

    response = await invite(client, authenticated_user, created_household, days)

    assert response.status_code == status, response.text

    if status == 201:

        expires_at = await db_connection.fetchval("SELECT expires_at FROM household_invitations")
        expected = datetime.now(timezone.utc) + timedelta(days = days)

        assert abs((expires_at - expected).total_seconds()) < 60

# Update: accepting around the expiry time

async def test_accept_just_before_expiry(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
    another_user: AuthenticatedUser,
    created_household: HouseholdResponse
):
    """
    Test
    1. An invitation a minute from expiry can still be accepted, which makes a membership
    2. It cannot be accepted twice
    """

    invitation_id = (await invite(client, authenticated_user, created_household)).json()["invitation_id"]
    await expire_in(db_connection, invitation_id, "1 minute")

    response = await accept(client, another_user, invitation_id)

    assert response.status_code == 200, response.text
    assert response.json()["household_id"] == str(created_household.household_id)
    assert await db_connection.fetchval(
        "SELECT status FROM household_memberships WHERE household_id = $1 AND user_id = $2",
        created_household.household_id,
        another_user.user_id
    ) == "ACTIVE"

    response = await accept(client, another_user, invitation_id)

    assert response.status_code == 409

async def test_accept_just_after_expiry(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
    another_user: AuthenticatedUser,
    created_household: HouseholdResponse
):
    """
    Test
    1. A second after expiry, the invitation is no longer listed and cannot be accepted
    2. No membership is made
    """

    invitation_id = (await invite(client, authenticated_user, created_household)).json()["invitation_id"]
    await expire_in(db_connection, invitation_id, "-1 second")

    listed = await client.get("/users/me/invitations", headers = another_user.headers)

    assert listed.json() == []

    response = await accept(client, another_user, invitation_id)

    assert response.status_code == 409
    assert await db_connection.fetchval("SELECT COUNT(*) FROM household_memberships WHERE user_id = $1", another_user.user_id) == 0
