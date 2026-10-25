from uuid import uuid4

import pytest

from app.schemas.households.households import HouseholdResponse
from tests.integration.fixtures.types import AuthenticatedUser

# Add @pytest.mark.anyio to all tests for async
pytestmark = pytest.mark.anyio

# Read and Update

@pytest.mark.parametrize("action", ["consume", "discard", "history"])
@pytest.mark.parametrize("storage_case", ["missing", "another_household"])
async def test_food_history_actions_reject_inaccessible_storage(
    client,
    authenticated_user: AuthenticatedUser,
    another_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    another_household: HouseholdResponse,
    created_food_storage,
    action,
    storage_case
):
    """
    Test
    1. Missing storage returns 404
    2. Membership in another household does not grant access to this storage
    """

    if storage_case == "missing":

        household_id = str(created_household.household_id)
        storage_id = uuid4()
        user = authenticated_user

    else:

        household_id = str(another_household.household_id)
        storage_id = created_food_storage["storage_id"]
        user = another_user

    headers = user.headers

    if action == "history":

        response = await client.get(
            f"/households/{household_id}/food/storage/{storage_id}/history",
            headers = headers
        )

    else:

        response = await client.post(
            f"/households/{household_id}/food/storage/{storage_id}/{action}",
            headers = headers,
            json = { "quantity": "1.00" }
        )

    assert response.status_code == 404
    assert response.json()["detail"] == "Food storage not found"
