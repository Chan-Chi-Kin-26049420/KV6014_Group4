import pytest

from tests.integration.fixtures.types import AuthenticatedUser

# Add @pytest.mark.anyio to all tests for async
pytestmark = pytest.mark.anyio

EMAIL = "noel@northumbria.ac.uk"

async def sign_in(client, password: str, email: str = EMAIL):

    return await client.post("/auth/login", data = {"username": email, "password": password})

async def outcomes(db_connection, email: str = EMAIL) -> list[str]:

    return [
        record["outcome"]
        for record in await db_connection.fetch("SELECT outcome FROM login_attempts WHERE attempted_email = $1 ORDER BY attempted_at", email)
    ]

# Create

async def test_repeated_failures_block_sign_in(client, db_connection, authenticated_user: AuthenticatedUser):
    """
    Test
    1. After five failures in 15 minutes, even the right password is refused for a while
    2. The refusal says when to try again and is recorded as throttled
    3. The member is told once, in their messages, when the limit is reached
    """

    for _ in range(5):
        assert (await sign_in(client, "Wrong123!")).status_code == 400

    response = await sign_in(client, "Test123!")

    assert response.status_code == 429
    assert "Try again in 15 minutes" in response.json()["detail"]
    assert response.headers["Retry-After"] == "900"
    assert (await outcomes(db_connection))[-1] == "THROTTLED"

    response = await client.get("/users/me/notifications", headers = authenticated_user.headers)
    messages = response.json()["notifications"]

    assert len(messages) == 1
    assert messages[0]["notification_type"] == "FAILED_LOGINS"
    assert messages[0]["details"] == {"failed_count": 5, "blocked_minutes": 15}
    assert messages[0]["household_id"] is None

async def test_successful_sign_in_starts_the_count_again(client, db_connection, authenticated_user: AuthenticatedUser):
    """
    Test
    1. Failures before a successful sign-in do not count towards the limit
    2. No sign-in alert is sent when five failures were not in a row
    """

    for _ in range(4):
        assert (await sign_in(client, "Wrong123!")).status_code == 400

    assert (await sign_in(client, "Test123!")).status_code == 200
    assert (await sign_in(client, "Wrong123!")).status_code == 400
    assert (await sign_in(client, "Test123!")).status_code == 200
    assert await db_connection.fetchval("SELECT COUNT(*) FROM notifications") == 0

async def test_failed_sign_in_alerts_can_be_turned_off(client, db_connection, authenticated_user: AuthenticatedUser):
    """
    Test
    1. A member who turned off sign-in alerts is still protected but not told
    """

    response = await client.put(
        "/users/me/notifications/preferences",
        headers = authenticated_user.headers,
        json = {"preferences": [{"notification_type": "FAILED_LOGINS", "enabled": False}]}
    )

    assert response.status_code == 200, response.text

    for _ in range(5):
        await sign_in(client, "Wrong123!")

    assert (await sign_in(client, "Test123!")).status_code == 429
    assert await db_connection.fetchval("SELECT COUNT(*) FROM notifications") == 0
