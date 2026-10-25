from uuid import UUID

import pytest
from httpx2 import AsyncClient

from tests.integration.fixtures.types import AuthenticatedUser

# Create

async def create_authenticated_user(
    client: AsyncClient,
    *,
    email: str,
    display_name: str
) -> AuthenticatedUser:
    
    data = {
        "email": email,
        "display_name": display_name,
        "password": "Test123!"
    }

    response = await client.post("/auth/register", json = data)
    assert response.status_code == 201, response.text
    user_id = UUID(response.json()["user_id"])

    response = await client.post(
        "/auth/login",
        data = {
            "username": data["email"],
            "password": data["password"]
        }
    )
    assert response.status_code == 200, response.text

    return AuthenticatedUser(
        user_id = user_id,
        token = response.json()["access_token"]
    )

@pytest.fixture
async def authenticated_user(client: AsyncClient) -> AuthenticatedUser:

    return await create_authenticated_user(
        client,
        email = "noel@northumbria.ac.uk",
        display_name = "Noel"
    )

@pytest.fixture
async def another_user(client: AsyncClient) -> AuthenticatedUser:

    return await create_authenticated_user(
        client,
        email = "another@northumbria.ac.uk",
        display_name = "Another Member"
    )
