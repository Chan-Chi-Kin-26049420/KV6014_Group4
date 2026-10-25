from uuid import UUID, uuid4

import pytest

# Add @pytest.mark.anyio to all tests for async
pytestmark = pytest.mark.anyio

# Create

async def test_create_recipe(
    client,
    db_connection,
    authenticated_user,
    created_household
):
    """
    Test
    1. An active household member can create a recipe
    2. Recipe information is saved under the requested household
    """

    response = await client.post(
        f"/households/{created_household['household_id']}/recipes",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" },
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
    assert record["household_id"] == UUID(created_household["household_id"])
    assert record["name"] == "Chicken rice"
    assert record["instructions"] == "Cook the chicken and serve with rice."
    assert record["servings"] == 2
    assert record["source_type"] == "USER"

@pytest.mark.parametrize("membership_status", [None, "INACTIVE"])
async def test_create_recipe_without_active_membership(
    client,
    db_connection,
    created_household,
    another_user,
    membership_status
):
    """
    Test
    1. Non-members and inactive members cannot create recipes
    2. Rejected requests do not insert recipes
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
        "SELECT COUNT(*) FROM recipes"
    )

    response = await client.post(
        f"/households/{household_id}/recipes",
        headers = { "Authorization": f"Bearer {another_user['token']}" },
        json = {
            "name": "Chicken rice",
            "instructions": "Cook the chicken and serve with rice.",
            "servings": 2,
            "source_type": "USER"
        }
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Active household membership required"

    count_after = await db_connection.fetchval(
        "SELECT COUNT(*) FROM recipes"
    )

    assert count_after == count_before

@pytest.mark.parametrize("token", [None, "invalid-token"])
async def test_create_recipe_requires_authentication(
    client,
    db_connection,
    created_household,
    token
):
    """
    Test
    1. Missing and invalid tokens cannot create recipes
    2. Rejected requests do not insert recipes
    """

    headers = {}

    if token is not None:
        headers["Authorization"] = f"Bearer {token}"

    count_before = await db_connection.fetchval(
        "SELECT COUNT(*) FROM recipes"
    )

    response = await client.post(
        f"/households/{created_household['household_id']}/recipes",
        headers = headers,
        json = {
            "name": "Chicken rice",
            "instructions": "Cook the chicken and serve with rice.",
            "servings": 2,
            "source_type": "USER"
        }
    )

    assert response.status_code == 401

    count_after = await db_connection.fetchval(
        "SELECT COUNT(*) FROM recipes"
    )

    assert count_after == count_before

# Read

async def test_get_recipes_by_household_id(
    client,
    authenticated_user,
    created_household,
    created_recipe,
    another_household_recipe
):
    """
    Test
    1. The recipe list contains the household's recipe
    2. Recipes belonging to another household are excluded
    """

    response = await client.get(
        f"/households/{created_household['household_id']}/recipes",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" }
    )

    assert response.status_code == 200
    assert response.json() == [created_recipe]

async def test_get_recipe_by_id(
    client,
    authenticated_user,
    created_household,
    created_recipe
):
    """
    Test
    1. An active member can read a recipe belonging to the household
    """

    response = await client.get(
        f"/households/{created_household['household_id']}"
        f"/recipes/{created_recipe['recipe_id']}",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" }
    )

    assert response.status_code == 200
    assert response.json() == created_recipe

@pytest.mark.parametrize("recipe_case", ["missing", "another_household"])
async def test_get_recipe_not_found(
    client,
    authenticated_user,
    created_household,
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
        f"/households/{created_household['household_id']}/recipes/{recipe_id}",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" }
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Recipe not found"
