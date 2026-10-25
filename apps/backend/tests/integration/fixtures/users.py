from uuid import UUID

import pytest

# Create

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
