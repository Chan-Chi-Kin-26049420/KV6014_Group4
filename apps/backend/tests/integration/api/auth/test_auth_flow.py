from uuid import UUID

import pytest

from app.core.security import hash_session_token

# Add @pytest.mark.anyio to all tests for async
pytestmark = pytest.mark.anyio

# Fixtures

@pytest.fixture
def register_data():
    return {
        "email": "noel@northumbria.ac.uk",
        "display_name": "Noel",
        "password": "Test123!"
    }

# Helpers

async def register(client, data):
    
    response = await client.post("/auth/register", json = data)

    assert response.status_code == 201, response.text
    return response.json()

async def login(client, data):
    
    response = await client.post(
        "/auth/login",
        data = {
            "username": data["email"],
            "password": data["password"]
        }
    )

    assert response.status_code == 200, response.text

    body = response.json()

    # Test if token looks ok before return
    assert body["token_type"] == "bearer"
    assert body["access_token"]

    return body["access_token"]

# Create

# Registration

async def test_register_user(client, db_connection, register_data):
    """
    Test
    1. Registration creates a database user
    2. Password is stored as an Argon2id hash
    3. Response does not contain password or hash fields
    """

    user = await register(client, register_data)

    record = await db_connection.fetchrow(
        "SELECT * FROM users WHERE email = $1",
        register_data["email"]
    )

    assert record is not None
    assert str(record["user_id"]) == user["user_id"]
    assert record["display_name"] == register_data["display_name"]
    assert record["password_hash"].startswith("$argon2id$")
    assert record["password_hash"] != register_data["password"]

    for field in ("password", "password_hash", "hashed_password"):
        assert field not in user

async def test_register_duplicate_email(client, db_connection, register_data):
    """
    Test
    1. The same email with different casing cannot create another user
    """

    await register(client, register_data)

    duplicate_data = register_data.copy()
    duplicate_data["email"] = register_data["email"].upper()

    response = await client.post(
        "/auth/register",
        json = duplicate_data
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "REGISTER_USER_ALREADY_EXISTS"

    count = await db_connection.fetchval(
        "SELECT COUNT(*) FROM users"
    )

    assert count == 1

async def test_register_cannot_set_privileged_flags(
    client,
    db_connection,
    register_data
):
    """
    Test
    1. Public registration cannot control protected account flags
    """

    data = register_data.copy()
    data.update({
        "is_active": False,
        "is_superuser": True,
        "is_verified": True
    })

    user = await register(client, data)

    record = await db_connection.fetchrow(
        "SELECT * FROM users WHERE user_id = $1",
        UUID(user["user_id"])
    )

    assert record["is_active"] is True
    assert record["is_superuser"] is False
    assert record["is_verified"] is False

async def test_same_password_produces_different_hashes(
    client,
    db_connection,
    register_data
):
    """
    Test
    1. Users with the same password receive different salted hashes
    """

    first_user = await register(client, register_data)

    second_data = register_data.copy()
    second_data["email"] = "another@northumbria.ac.uk"

    second_user = await register(client, second_data)

    first_hash = await db_connection.fetchval(
        "SELECT password_hash FROM users WHERE user_id = $1",
        UUID(first_user["user_id"])
    )

    second_hash = await db_connection.fetchval(
        "SELECT password_hash FROM users WHERE user_id = $1",
        UUID(second_user["user_id"])
    )

    assert first_hash != second_hash

# Session creation

async def test_login_and_get_current_user(
    client,
    db_connection,
    register_data
):
    """
    Test
    1. Correct credentials create a session
    2. Database stores the token hash instead of the original token
    3. The token retrieves the correct user
    """

    user = await register(client, register_data)
    token = await login(client, register_data)

    session = await db_connection.fetchrow(
        "SELECT * FROM user_sessions WHERE user_id = $1",
        UUID(user["user_id"])
    )

    assert session is not None
    assert session["token_hash"] != token
    assert session["token_hash"] == hash_session_token(token)
    assert session["expires_at"] > session["created_at"]
    assert session["revoked_at"] is None

    response = await client.get(
        "/users/me",
        headers = {"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert response.json()["user_id"] == user["user_id"]
    assert response.json()["email"] == register_data["email"]

@pytest.mark.parametrize(
    "case",
    ["wrong_password", "unknown_email", "inactive_user"]
)
async def test_login_rejected(
    client,
    db_connection,
    register_data,
    case
):
    """
    Test
    1. Invalid credentials or an inactive user cannot log in
    2. Failed login does not create a session
    """

    user = await register(client, register_data)

    credentials = {
        "username": register_data["email"],
        "password": register_data["password"]
    }

    if case == "wrong_password":
        credentials["password"] = "wrong-password"

    elif case == "unknown_email":
        credentials["username"] = "unknown@northumbria.ac.uk"

    else:
        
        # Set as inactive first to test inactive_user login
        await db_connection.execute(
            "UPDATE users SET is_active = FALSE WHERE user_id = $1",
            UUID(user["user_id"])
        )

    response = await client.post(
        "/auth/login",
        data = credentials
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "LOGIN_BAD_CREDENTIALS"

    count = await db_connection.fetchval(
        "SELECT COUNT(*) FROM user_sessions"
    )

    assert count == 0

# Read

@pytest.mark.parametrize("token", [None, "invalid-token"])
async def test_current_user_requires_valid_token(client, token):
    """
    Test
    1. Missing or invalid tokens cannot access the current user
    """

    headers = {}

    if token is not None:
        headers["Authorization"] = f"Bearer {token}"

    response = await client.get("/users/me", headers = headers)

    assert response.status_code == 401

@pytest.mark.parametrize(
    "case",
    ["expired_session", "revoked_session", "inactive_user"]
)
async def test_existing_token_becomes_invalid(
    client,
    db_connection,
    register_data,
    case
):
    """
    Test
    1. Previously valid tokens stop working after expiry or revocation
    2. Previously valid tokens stop working when the user is inactive
    """

    user = await register(client, register_data)
    token = await login(client, register_data)
    token_hash = hash_session_token(token)

    if case == "expired_session":
        
        await db_connection.execute(
            """
            UPDATE user_sessions
            SET expires_at = CURRENT_TIMESTAMP - INTERVAL '1 second'
            WHERE token_hash = $1
            """,
            token_hash
        )

    elif case == "revoked_session":
        
        await db_connection.execute(
            """
            UPDATE user_sessions
            SET revoked_at = CURRENT_TIMESTAMP
            WHERE token_hash = $1
            """,
            token_hash
        )

    else:
        
        await db_connection.execute(
            "UPDATE users SET is_active = FALSE WHERE user_id = $1",
            UUID(user["user_id"])
        )

    response = await client.get(
        "/users/me",
        headers = {"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 401

# Update

# Session revocation

async def test_logout_revokes_and_preserves_session(
    client,
    db_connection,
    register_data
):
    """
    Test
    1. Logout revokes the session without deleting it
    2. The old token cannot access authenticated routes
    """

    # Register and login first
    await register(client, register_data)
    token = await login(client, register_data)
    headers = {"Authorization": f"Bearer {token}"}

    response = await client.post("/auth/logout", headers = headers)

    assert response.status_code == 204

    session = await db_connection.fetchrow(
        "SELECT * FROM user_sessions WHERE token_hash = $1",
        hash_session_token(token)
    )

    assert session is not None
    assert session["revoked_at"] is not None

    response = await client.get("/users/me", headers = headers)

    assert response.status_code == 401

async def test_logout_preserves_other_sessions(client, register_data):
    """
    Test
    1. Logging out one session does not revoke another session
    """

    await register(client, register_data)

    # Create two login session
    first_token = await login(client, register_data)
    second_token = await login(client, register_data)

    response = await client.post(
        "/auth/logout",
        headers = {"Authorization": f"Bearer {first_token}"}
    )

    assert response.status_code == 204

    first_response = await client.get(
        "/users/me",
        headers = {"Authorization": f"Bearer {first_token}"}
    )

    second_response = await client.get(
        "/users/me",
        headers = {"Authorization": f"Bearer {second_token}"}
    )

    assert first_response.status_code == 401
    assert second_response.status_code == 200