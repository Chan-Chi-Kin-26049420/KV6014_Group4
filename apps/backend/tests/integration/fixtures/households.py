import pytest
from httpx2 import AsyncClient
from app.schemas.households.households import HouseholdResponse
from tests.integration.fixtures.types import AuthenticatedUser

# Create

@pytest.fixture
async def created_household(
    client: AsyncClient,
    authenticated_user: AuthenticatedUser
) -> HouseholdResponse:

    response = await client.post(
        "/households",
        headers = authenticated_user.headers,
        json = {"display_name": "Noel's Household"}
    )

    assert response.status_code == 201, response.text

    return HouseholdResponse.model_validate(response.json())

@pytest.fixture
async def another_household(
    client: AsyncClient,
    another_user: AuthenticatedUser
) -> HouseholdResponse:

    response = await client.post(
        "/households",
        headers = another_user.headers,
        json = { "display_name": "Another Household" }
    )

    assert response.status_code == 201, response.text

    return HouseholdResponse.model_validate(response.json())
