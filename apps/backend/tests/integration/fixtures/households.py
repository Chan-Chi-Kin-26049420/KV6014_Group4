import pytest

# Create

@pytest.fixture
async def created_household(client, authenticated_user):

    response = await client.post(
        "/households",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" },
        json = {"display_name": "Noel's Household"}
    )

    assert response.status_code == 201, response.text

    return response.json()

@pytest.fixture
async def another_household(client, another_user):

    response = await client.post(
        "/households",
        headers = { "Authorization": f"Bearer {another_user['token']}" },
        json = { "display_name": "Another Household" }
    )

    assert response.status_code == 201, response.text

    return response.json()
