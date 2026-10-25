import pytest
from asyncpg import Connection
from httpx2 import AsyncClient
from app.schemas.households.households import HouseholdResponse
from app.services.households.access import HouseholdAccess
from app.services.households.permissions import require_household_access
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

# Read

@pytest.fixture
async def household_access(
    db_connection: Connection,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse
) -> HouseholdAccess:

    return await require_household_access(
        db_connection,
        household_id = created_household.household_id,
        user_id = authenticated_user.user_id
    )

@pytest.fixture
async def concurrent_household_access(
    another_db_connection: Connection,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse
) -> HouseholdAccess:

    return await require_household_access(
        another_db_connection,
        household_id = created_household.household_id,
        user_id = authenticated_user.user_id
    )
