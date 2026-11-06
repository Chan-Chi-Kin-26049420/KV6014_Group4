from uuid import UUID

import pytest

from app.schemas.households.households import HouseholdResponse
from tests.integration.fixtures.types import AuthenticatedUser
from uuid import uuid4

# Add @pytest.mark.anyio to all tests for async
pytestmark = pytest.mark.anyio

# Create

async def test_create_recipe(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse
):
    """
    Test
    1. An active household member can create a recipe
    2. Recipe information is saved under the requested household
    """

    response = await client.post(
        f"/households/{created_household.household_id}/recipes",
        headers = authenticated_user.headers,
        json = {
            "name": "Chicken rice",
            "instructions": "Cook the chicken and serve with rice.",
            "servings": 2,
            "source_type": "USER"
        }
    )

    assert response.status_code == 201

    record = await db_connection.fetchrow(
        "SELECT * FROM recipes WHERE recipe_id = $1",
        UUID(response.json()["recipe_id"])
    )

    assert record is not None
    assert record["household_id"] == created_household.household_id
    assert record["name"] == "Chicken rice"
    assert record["instructions"] == "Cook the chicken and serve with rice."
    assert record["servings"] == 2
    assert record["source_type"] == "USER"

# Edge cases

async def test_get_recipes_by_household_id(
    client,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    created_recipe,
    another_household_recipe
):
    """
    Test
    1. The recipe list contains the household's recipe
    2. Recipes belonging to another household are excluded
    """

    response = await client.get(
        f"/households/{created_household.household_id}/recipes",
        headers = authenticated_user.headers
    )

    assert response.status_code == 200

    # The list shows recipe summaries; ingredients come with a single recipe
    assert response.json() == [{
        **{key: value for key, value in created_recipe.items() if key != "ingredients"},
        "household_id": str(created_household.household_id),
        "name": "Chicken rice",
        "instructions": "Cook the chicken and serve with rice.",
        "servings": 2,
        "source_type": "USER"
    }]

async def test_get_recipe_by_id(
    client,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    created_recipe
):
    """
    Test
    1. An active member can read a recipe belonging to the household
    """

    response = await client.get(
        f"/households/{created_household.household_id}"
        f"/recipes/{created_recipe['recipe_id']}",
        headers = authenticated_user.headers
    )

    assert response.status_code == 200

    body = response.json()

    assert body["recipe_id"] == created_recipe["recipe_id"]
    assert body["household_id"] == str(created_household.household_id)
    assert body["name"] == "Chicken rice"
    assert body["instructions"] == "Cook the chicken and serve with rice."
    assert body["servings"] == 2
    assert body["source_type"] == "USER"
    assert body["created_at"] == created_recipe["created_at"]
    assert body["updated_at"] == created_recipe["updated_at"]

@pytest.mark.parametrize("recipe_case", ["missing", "another_household"])
async def test_get_recipe_not_found(
    client,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    another_household_recipe,
    recipe_case
):
    """
    Test
    1. Missing recipes return 404
    2. Another household's recipe cannot be read through the current household
    """

    recipe_id = uuid4()

    if recipe_case == "another_household":
        recipe_id = another_household_recipe["recipe_id"]

    response = await client.get(
        f"/households/{created_household.household_id}/recipes/{recipe_id}",
        headers = authenticated_user.headers
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Recipe not found"
