from datetime import date
from uuid import UUID, uuid4

import pytest

# Add @pytest.mark.anyio to all tests for async
pytestmark = pytest.mark.anyio

# Create

@pytest.mark.parametrize("include_recipe", [False, True])
async def test_create_meal(
    client,
    db_connection,
    authenticated_user,
    created_household,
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
        f"/households/{created_household['household_id']}/meals",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" },
        json = data
    )

    assert response.status_code == 201

    record = await db_connection.fetchrow(
        "SELECT * FROM meals WHERE meal_id = $1",
        UUID(response.json()["meal_id"])
    )

    assert record is not None
    assert record["household_id"] == UUID(created_household["household_id"])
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
    authenticated_user,
    created_household,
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
        f"/households/{created_household['household_id']}/meals",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" },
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

@pytest.mark.parametrize("membership_status", [None, "INACTIVE"])
async def test_create_meal_requires_active_membership(
    client,
    db_connection,
    created_household,
    another_user,
    membership_status
):
    """
    Test
    1. Non-members and inactive members cannot create meals
    2. Rejected requests do not insert meals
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

    count_before = await db_connection.fetchval(
        "SELECT COUNT(*) FROM meals"
    )

    response = await client.post(
        f"/households/{household_id}/meals",
        headers = { "Authorization": f"Bearer {another_user['token']}" },
        json = {
            "meal_date": "2026-10-21",
            "meal_type": "DINNER",
            "description": "Chicken rice"
        }
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Active household membership required"

    count_after = await db_connection.fetchval(
        "SELECT COUNT(*) FROM meals"
    )

    assert count_after == count_before

@pytest.mark.parametrize("token", [None, "invalid-token"])
async def test_create_meal_requires_authentication(
    client,
    db_connection,
    created_household,
    token
):
    """
    Test
    1. Missing and invalid tokens cannot create meals
    2. Rejected requests do not insert meals
    """

    headers = {}

    if token is not None:
        headers["Authorization"] = f"Bearer {token}"

    count_before = await db_connection.fetchval(
        "SELECT COUNT(*) FROM meals"
    )

    response = await client.post(
        f"/households/{created_household['household_id']}/meals",
        headers = headers,
        json = {
            "meal_date": "2026-10-21",
            "meal_type": "DINNER",
            "description": "Chicken rice"
        }
    )

    assert response.status_code == 401

    count_after = await db_connection.fetchval(
        "SELECT COUNT(*) FROM meals"
    )

    assert count_after == count_before

# Read

async def test_get_meals_by_household_id(
    client,
    authenticated_user,
    created_household,
    created_meal,
    another_household_meal
):
    """
    Test
    1. The meal list contains the household's meal
    2. Meals belonging to another household are excluded
    """

    response = await client.get(
        f"/households/{created_household['household_id']}/meals",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" }
    )

    assert response.status_code == 200
    assert response.json() == [created_meal]

async def test_get_meal_by_id(
    client,
    authenticated_user,
    created_household,
    created_meal
):
    """
    Test
    1. An active member can read a meal belonging to the household
    """

    response = await client.get(
        f"/households/{created_household['household_id']}"
        f"/meals/{created_meal['meal_id']}",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" }
    )

    assert response.status_code == 200
    assert response.json() == created_meal

@pytest.mark.parametrize("meal_case", ["missing", "another_household"])
async def test_get_meal_not_found(
    client,
    authenticated_user,
    created_household,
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
        f"/households/{created_household['household_id']}/meals/{meal_id}",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" }
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Meal not found"
