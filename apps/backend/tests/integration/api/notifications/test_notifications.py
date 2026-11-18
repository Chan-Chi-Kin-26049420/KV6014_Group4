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
    1. Moving a meal tells every other member, with the meal, the change and who made it
    2. Renaming is recorded on the meal but tells no one
    3. The member who made the change is not told about their own change, and new messages are unread
    """

    await join(db_connection, created_household, another_user)

    response = await client.patch(
        f"/households/{created_household.household_id}/meals/{created_meal['meal_id']}",
        headers = authenticated_user.headers,
        json = {"local_date": day(), "meal_date": day(2), "description": "Beef noodles"}
    )

    assert response.status_code == 200, response.text

    messages = await inbox(client, another_user)

    assert messages["unread_count"] == 1
    assert [message["change_type"] for message in messages["notifications"]] == ["RESCHEDULED"]

    moved = messages["notifications"][0]
    assert moved["notification_type"] == "MEAL_CHANGED"
    assert moved["household_name"] == created_household.display_name
    assert moved["changed_by_name"] == "Noel"
    assert moved["change_details"] == {"from_date": day(1), "from_type": "DINNER", "to_date": day(2), "to_type": "DINNER"}
    assert moved["meal"]["meal_id"] == created_meal["meal_id"]
    assert moved["meal"]["description"] == "Beef noodles"
    assert moved["read"] is False

    assert await inbox(client, authenticated_user) == {"unread_count": 0, "notifications": []}

async def test_meal_plans_notify_other_members(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
    another_user: AuthenticatedUser,
    created_household: HouseholdResponse
):
    """
    Test
    1. Planning a meal, saying who is eating and adding or declining a wish each tell every other member
    2. Giving the same answer about eating again tells no one
    """

    await join(db_connection, created_household, another_user)

    base = f"/households/{created_household.household_id}/meals"

    meal = await client.post(base, headers = authenticated_user.headers, json = {"meal_date": day(1), "local_date": day(), "meal_type": "DINNER", "description": "Chicken rice"})

    assert meal.status_code == 201, meal.text

    meal_id = meal.json()["meal_id"]

    for _ in range(2):
        attending = await client.put(f"{base}/{meal_id}/attendance/me", headers = authenticated_user.headers, json = {"attendance_status": "ATTENDING"})
        assert attending.status_code == 200, attending.text

    wish = await client.post(f"{base}/{meal_id}/suggestions", headers = authenticated_user.headers, json = {"local_date": day(), "description": "Soup"})
    declined = await client.post(f"{base}/{meal_id}/suggestions/{wish.json()['suggestion_id']}/decline", headers = authenticated_user.headers)

    assert declined.status_code == 204, declined.text

    messages = (await inbox(client, another_user))["notifications"]

    assert [message["change_type"] for message in messages] == ["WISH_DECLINED", "WISH_ADDED", "ATTENDANCE_CHANGED", "CREATED"]
    assert messages[0]["change_details"]["description"] == "Soup"
    assert messages[2]["change_details"] == {"attendance_status": "ATTENDING"}
    assert {message["meal"]["meal_id"] for message in messages} == {meal_id}

async def test_reserved_food_is_recorded_without_notifying(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
    another_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    created_meal,
    created_food_storage
):
    """
    Test
    1. Reserving food is recorded on the meal
    2. It tells no one, so a recipe's ingredients do not send a message each
    """

    await join(db_connection, created_household, another_user)

    base = f"/households/{created_household.household_id}/meals/{created_meal['meal_id']}"

    response = await client.patch(
        f"{base}/allocations",
        headers = authenticated_user.headers,
        json = {"allocations": [{"storage_id": created_food_storage["storage_id"], "allocated_quantity": "200.00"}]}
    )

    assert response.status_code == 200, response.text

    changes = await client.get(f"{base}/changes", headers = authenticated_user.headers)

    assert changes.json()[0]["change_type"] == "FOOD_RESERVED"
    assert (await inbox(client, another_user))["notifications"] == []

async def test_invitation_notifies_the_invited_account(
    client,
    authenticated_user: AuthenticatedUser,
    another_user: AuthenticatedUser,
    created_household: HouseholdResponse
):
    """
    Test
    1. Inviting an account tells it who invited it and to which household
    2. The message is shown before the account is a member
    3. The message goes away once the invitation is accepted
    """

    response = await client.post(
        f"/households/{created_household.household_id}/invitations",
        headers = authenticated_user.headers,
        json = {"email": "another@northumbria.ac.uk", "expires_in_days": 7}
    )

    assert response.status_code == 201, response.text

    messages = await inbox(client, another_user)

    assert messages["unread_count"] == 1

    invitation = messages["notifications"][0]
    assert invitation["notification_type"] == "INVITATION"
    assert invitation["household_id"] == str(created_household.household_id)
    assert invitation["household_name"] == created_household.display_name
    assert invitation["invited_by_name"] == "Noel"
    assert invitation["meal"] is None

    accepted = await client.post(
        f"/users/me/invitations/{response.json()['invitation_id']}/accept",
        headers = another_user.headers
    )

    assert accepted.status_code == 200, accepted.text

    messages = await inbox(client, another_user)

    assert messages["unread_count"] == 0
    assert messages["notifications"] == []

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

    assert response.json() == [{"notification_type": "MEAL_CHANGED", "enabled": True}, {"notification_type": "INVITATION", "enabled": True}, {"notification_type": "FAILED_LOGINS", "enabled": True}]

    response = await client.put(
        "/users/me/notifications/preferences",
        headers = another_user.headers,
        json = {"preferences": [{"notification_type": "MEAL_CHANGED", "enabled": False}]}
    )

    assert response.status_code == 200, response.text
    assert response.json() == [{"notification_type": "MEAL_CHANGED", "enabled": False}, {"notification_type": "INVITATION", "enabled": True}, {"notification_type": "FAILED_LOGINS", "enabled": True}]

    await client.patch(
        f"/households/{created_household.household_id}/meals/{created_meal['meal_id']}",
        headers = authenticated_user.headers,
        json = {"local_date": day(), "meal_date": day(2)}
    )

    assert (await inbox(client, another_user))["notifications"] == []

    response = await client.put(
        "/users/me/notifications/preferences",
        headers = another_user.headers,
        json = {"preferences": [{"notification_type": "MEAL_CHANGED", "enabled": True}, {"notification_type": "MEAL_CHANGED", "enabled": False}]}
    )

    assert response.status_code == 422
