from datetime import date
from uuid import UUID, uuid4

import pytest

from app.schemas.households.households import HouseholdResponse
from tests.integration.fixtures.types import AuthenticatedUser

# Add @pytest.mark.anyio to all tests for async
pytestmark = pytest.mark.anyio

# Create

@pytest.mark.parametrize("include_recipe", [False, True])
async def test_create_meal(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    created_recipe,
    include_recipe
):
    """
    Test
    1. A meal can be created with or without a recipe
    2. Meal information is saved under the requested household
    3. New meals receive PLANNED status
    """

    data = {
        "meal_date": "2026-10-21",
        "meal_type": "DINNER",
        "description": "Chicken rice",
        "remarks": "Prepare at 7 pm"
    }

    recipe_id = None

    if include_recipe:

        recipe_id = UUID(created_recipe["recipe_id"])
        data["recipe_id"] = str(recipe_id)

    response = await client.post(
        f"/households/{created_household.household_id}/meals",
        headers = authenticated_user.headers,
        json = data
    )

    assert response.status_code == 201

    record = await db_connection.fetchrow(
        "SELECT * FROM meals WHERE meal_id = $1",
        UUID(response.json()["meal_id"])
    )

    assert record is not None
    assert record["household_id"] == created_household.household_id
    assert record["recipe_id"] == recipe_id
    assert record["meal_date"] == date(2026, 10, 21)
    assert record["meal_type"] == "DINNER"
    assert record["description"] == "Chicken rice"
    assert record["remarks"] == "Prepare at 7 pm"
    assert record["status"] == "PLANNED"

@pytest.mark.parametrize("recipe_case", ["missing", "another_household"])
async def test_create_meal_rejects_unavailable_recipe(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    another_household_recipe,
    recipe_case
):
    """
    Test
    1. Missing recipes and another household's recipes cannot be linked
    2. Rejected requests do not insert meals
    """

    recipe_id = str(uuid4())

    if recipe_case == "another_household":
        recipe_id = another_household_recipe["recipe_id"]

    count_before = await db_connection.fetchval(
        "SELECT COUNT(*) FROM meals"
    )

    response = await client.post(
        f"/households/{created_household.household_id}/meals",
        headers = authenticated_user.headers,
        json = {
            "meal_date": "2026-10-21",
            "meal_type": "DINNER",
            "description": "Chicken rice",
            "recipe_id": recipe_id
        }
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Recipe not found"

    count_after = await db_connection.fetchval(
        "SELECT COUNT(*) FROM meals"
    )

    assert count_after == count_before

# Read

async def test_get_meals_by_household_id(
    client,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    created_meal,
    another_household_meal
):
    """
    Test
    1. The meal list contains the household's meal
    2. Meals belonging to another household are excluded
    """

    response = await client.get(
        f"/households/{created_household.household_id}/meals",
        headers = authenticated_user.headers
    )

    assert response.status_code == 200

    assert response.json() == [{
        **created_meal,
        "household_id": str(created_household.household_id),
        "recipe_id": None,
        "meal_date": "2026-10-21",
        "meal_type": "DINNER",
        "description": "Chicken rice",
        "remarks": None,
        "status": "PLANNED"
    }]

async def test_get_meal_by_id(
    client,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    created_meal
):
    """
    Test
    1. An active member can read a meal belonging to the household
    """

    response = await client.get(
        f"/households/{created_household.household_id}"
        f"/meals/{created_meal['meal_id']}",
        headers = authenticated_user.headers
    )

    assert response.status_code == 200

    body = response.json()

    assert body["meal_id"] == created_meal["meal_id"]
    assert body["household_id"] == str(created_household.household_id)
    assert body["recipe_id"] is None
    assert body["meal_date"] == "2026-10-21"
    assert body["meal_type"] == "DINNER"
    assert body["description"] == "Chicken rice"
    assert body["remarks"] is None
    assert body["status"] == "PLANNED"
    assert body["created_at"] == created_meal["created_at"]
    assert body["updated_at"] == created_meal["updated_at"]

@pytest.mark.parametrize("meal_case", ["missing", "another_household"])
async def test_get_meal_not_found(
    client,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    another_household_meal,
    meal_case
):
    """
    Test
    1. Missing meals return 404
    2. Another household's meal cannot be read through the current household
    """

    meal_id = uuid4()

    if meal_case == "another_household":
        meal_id = another_household_meal["meal_id"]

    response = await client.get(
        f"/households/{created_household.household_id}/meals/{meal_id}",
        headers = authenticated_user.headers
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Meal not found"
