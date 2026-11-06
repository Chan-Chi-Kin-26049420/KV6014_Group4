import pytest

from app.schemas.households.households import HouseholdResponse
from tests.dates import day
from tests.integration.fixtures.types import AuthenticatedUser

# Add @pytest.mark.anyio to all tests for async
pytestmark = pytest.mark.anyio

async def join(db_connection, household: HouseholdResponse, user: AuthenticatedUser) -> None:

    await db_connection.execute(
        "INSERT INTO household_memberships (household_id, user_id, role, status) VALUES ($1, $2, 'MEMBER', 'ACTIVE')",
        household.household_id,
        user.user_id
    )

async def inbox(client, user: AuthenticatedUser) -> dict:

    response = await client.get("/users/me/notifications", headers = user.headers)

    assert response.status_code == 200, response.text

    return response.json()

# Create

async def test_meal_change_notifies_other_members(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
    another_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    created_meal
):
    """
    Test
    1. Changing a meal tells every other member, with the meal, the change and who made it
    2. The member who made the change is not told about their own change
    3. Each change is one message, and new messages are unread
    """

    await join(db_connection, created_household, another_user)

    response = await client.patch(
        f"/households/{created_household.household_id}/meals/{created_meal['meal_id']}",
        headers = authenticated_user.headers,
        json = {"local_date": day(), "meal_date": day(2), "description": "Beef noodles"}
    )

    assert response.status_code == 200, response.text

    messages = await inbox(client, another_user)

    assert messages["unread_count"] == 2
    assert [message["change_type"] for message in messages["notifications"]] == ["RENAMED", "RESCHEDULED"]

    renamed = messages["notifications"][0]
    assert renamed["notification_type"] == "MEAL_CHANGED"
    assert renamed["household_name"] == created_household.display_name
    assert renamed["changed_by_name"] == "Noel"
    assert renamed["change_details"] == {"from": "Chicken rice", "to": "Beef noodles"}
    assert renamed["meal"]["meal_id"] == created_meal["meal_id"]
    assert renamed["meal"]["description"] == "Beef noodles"
    assert renamed["read"] is False

    assert await inbox(client, authenticated_user) == {"unread_count": 0, "notifications": []}

# Update

# Preferences

async def test_notification_preferences(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
    another_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    created_meal
):
    """
    Test
    1. Every type of message is on until the member turns it off
    2. A member who turned off meal changes gets no message about them; others still do
    3. Types not listed in a save stay as they are, and each type is listed once
    """

    await join(db_connection, created_household, another_user)

    response = await client.get("/users/me/notifications/preferences", headers = another_user.headers)

    assert response.json() == [{"notification_type": "MEAL_CHANGED", "enabled": True}, {"notification_type": "FAILED_LOGINS", "enabled": True}]

    response = await client.put(
        "/users/me/notifications/preferences",
        headers = another_user.headers,
        json = {"preferences": [{"notification_type": "MEAL_CHANGED", "enabled": False}]}
    )

    assert response.status_code == 200, response.text
    assert response.json() == [{"notification_type": "MEAL_CHANGED", "enabled": False}, {"notification_type": "FAILED_LOGINS", "enabled": True}]

    await client.patch(
        f"/households/{created_household.household_id}/meals/{created_meal['meal_id']}",
        headers = authenticated_user.headers,
        json = {"local_date": day(), "description": "Beef noodles"}
    )

    assert (await inbox(client, another_user))["notifications"] == []

    response = await client.put(
        "/users/me/notifications/preferences",
        headers = another_user.headers,
        json = {"preferences": [{"notification_type": "MEAL_CHANGED", "enabled": True}, {"notification_type": "MEAL_CHANGED", "enabled": False}]}
    )

    assert response.status_code == 422
