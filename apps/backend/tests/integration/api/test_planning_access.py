from uuid import UUID

import pytest

# Add @pytest.mark.anyio to all tests for async
pytestmark = pytest.mark.anyio
    
# Read

@pytest.mark.parametrize("membership_status", [None, "INACTIVE"])
@pytest.mark.parametrize(
    "resource",
    [
        "recipes",
        "recipe",
        "meals",
        "meal",
        "allocations",
        "availability"
    ]
)
async def test_read_meal_planning_without_active_membership(
    client,
    db_connection,
    created_household,
    created_recipe,
    created_meal,
    created_food_storage,
    another_user,
    membership_status,
    resource
):
    """
    Test
    1. Non-members and inactive members cannot read household planning data
    """

    household_id = UUID(created_household["household_id"])

    if membership_status is not None:
        await db_connection.execute(
            """
            INSERT INTO household_memberships (household_id, user_id, role, status)
            VALUES ($1, $2, 'MEMBER', $3)
            """,
            household_id,
            another_user["user_id"],
            membership_status
        )

    paths = {
        "recipes": "/recipes",
        "recipe": f"/recipes/{created_recipe['recipe_id']}",
        "meals": "/meals",
        "meal": f"/meals/{created_meal['meal_id']}",
        "allocations": f"/meals/{created_meal['meal_id']}/allocations",
        "availability": (
            f"/food/storage/{created_food_storage['storage_id']}/availability"
        )
    }

    response = await client.get(
        f"/households/{household_id}{paths[resource]}",
        headers = { "Authorization": f"Bearer {another_user['token']}" }
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Active household membership required"

@pytest.mark.parametrize("token", [None, "invalid-token"])
@pytest.mark.parametrize(
    "resource",
    [
        "recipes",
        "recipe",
        "meals",
        "meal",
        "allocations",
        "availability"
    ]
)
async def test_read_planning_requires_authentication(
    client,
    created_household,
    created_recipe,
    created_meal,
    created_food_storage,
    token,
    resource
):
    """
    Test
    1. Missing and invalid tokens cannot read household planning data
    """

    headers = {}

    if token is not None:
        headers["Authorization"] = f"Bearer {token}"

    paths = {
        "recipes": "/recipes",
        "recipe": f"/recipes/{created_recipe['recipe_id']}",
        "meals": "/meals",
        "meal": f"/meals/{created_meal['meal_id']}",
        "allocations": f"/meals/{created_meal['meal_id']}/allocations",
        "availability": (
            f"/food/storage/{created_food_storage['storage_id']}/availability"
        )
    }

    response = await client.get(
        f"/households/{created_household['household_id']}{paths[resource]}",
        headers = headers
    )

    assert response.status_code == 401
