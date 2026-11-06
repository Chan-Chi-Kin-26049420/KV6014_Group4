import pytest

from tests.integration.fixtures.types import AuthenticatedUser

# Add @pytest.mark.anyio to all tests for async
pytestmark = pytest.mark.anyio

async def sign_in(client, email: str, password: str):

    return await client.post("/auth/login", data = {"username": email, "password": password})

# Update

async def test_change_name(client, authenticated_user: AuthenticatedUser):
    """
    Test
    1. Members change their own name without their password
    """

    response = await client.patch(
        "/users/me",
        headers = authenticated_user.headers,
        json = {"display_name": "  Noel Chan  "}
    )

    assert response.status_code == 200, response.text
    assert response.json()["display_name"] == "Noel Chan"

    response = await client.get("/users/me", headers = authenticated_user.headers)

    assert response.json()["display_name"] == "Noel Chan"

async def test_change_password_signs_out_other_sessions(client, authenticated_user: AuthenticatedUser):
    """
    Test
    1. A new password needs the current one and the usual length
    2. It signs out every other session but keeps this one
    3. Only the new password signs in afterwards
    """

    other = await sign_in(client, "noel@northumbria.ac.uk", "Test123!")
    other_headers = {"Authorization": f"Bearer {other.json()['access_token']}"}

    response = await client.patch(
        "/users/me",
        headers = authenticated_user.headers,
        json = {"new_password": "short", "current_password": "Test123!"}
    )

    assert response.status_code == 422

    response = await client.patch(
        "/users/me",
        headers = authenticated_user.headers,
        json = {"new_password": "NewPass123!", "current_password": "Test123!"}
    )

    assert response.status_code == 200, response.text
    assert (await client.get("/users/me", headers = authenticated_user.headers)).status_code == 200
    assert (await client.get("/users/me", headers = other_headers)).status_code == 401
    assert (await sign_in(client, "noel@northumbria.ac.uk", "Test123!")).status_code == 400
    assert (await sign_in(client, "noel@northumbria.ac.uk", "NewPass123!")).status_code == 200

# Read: stored passwords

async def test_same_password_gets_different_hashes(client, db_connection, authenticated_user: AuthenticatedUser, another_user: AuthenticatedUser):
    """
    Test
    1. Two accounts with the same password store different salted Argon2id hashes
    """

    hashes = [record["password_hash"] for record in await db_connection.fetch("SELECT password_hash FROM users")]

    assert len(hashes) == 2
    assert all(value.startswith("$argon2id$") for value in hashes)
    assert hashes[0] != hashes[1]
    assert hashes[0].split("$")[4] != hashes[1].split("$")[4]
