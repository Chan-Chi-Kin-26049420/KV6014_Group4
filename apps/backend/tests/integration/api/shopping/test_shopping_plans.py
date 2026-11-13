from uuid import UUID

import pytest

from app.schemas.households.households import HouseholdResponse
from tests.dates import day
from tests.integration.fixtures.types import AuthenticatedUser
from uuid import uuid4

# Add @pytest.mark.anyio to all tests for async
pytestmark = pytest.mark.anyio

def plans_path(household: HouseholdResponse) -> str:

    return f"/households/{household.household_id}/shopping/plans"

async def create_plan(client, user: AuthenticatedUser, household: HouseholdResponse, name: str = "Saturday big shop") -> dict:

    response = await client.post(plans_path(household), headers = user.headers, json = {"name": name, "shop_date": day(2)})

    assert response.status_code == 201, response.text

    return response.json()

async def add_item(client, user: AuthenticatedUser, household: HouseholdResponse, plan: dict, name: str, quantity: str, unit: str) -> dict:

    response = await client.post(
        f"{plans_path(household)}/{plan['plan_id']}/items",
        headers = user.headers,
        json = {"name": name, "quantity": quantity, "unit": unit}
    )

    assert response.status_code == 201, response.text

    return response.json()

async def get_plan(client, user: AuthenticatedUser, household: HouseholdResponse, plan: dict) -> dict:

    response = await client.get(f"{plans_path(household)}/{plan['plan_id']}", headers = user.headers, params = {"local_date": day()})

    assert response.status_code == 200, response.text

    return response.json()

async def plan_meal_needing_nori(client, user: AuthenticatedUser, household: HouseholdResponse) -> None:

    base = f"/households/{household.household_id}"

    recipe = await client.post(f"{base}/recipes", headers = user.headers, json = {
        "name": "Rice rolls", "instructions": "Roll and serve.", "servings": 2, "source_type": "USER",
        "ingredients": [{"name": "Nori", "quantity": "2", "unit": "piece"}]
    })

    response = await client.post(f"{base}/meals/from-recipe", headers = user.headers, json = {
        "meal_date": day(1), "local_date": day(), "meal_type": "DINNER", "recipe_id": recipe.json()["recipe_id"]
    })

    assert response.status_code == 201, response.text

# Create

async def test_create_and_list_shopping_plans(
    client,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse
):
    """
    Test
    1. A member can create named shopping plans, with or without a day
    2. Plans list open plans by day, plans without a day last, with who made them and item counts
    """

    later = await create_plan(client, authenticated_user, created_household)

    response = await client.post(plans_path(created_household), headers = authenticated_user.headers, json = {"name": " Corner shop "})
    undated = response.json()

    response = await client.post(plans_path(created_household), headers = authenticated_user.headers, json = {"name": "Tonight", "shop_date": day()})
    sooner = response.json()

    assert later["name"] == "Saturday big shop" and later["shop_date"] == day(2)
    assert later["status"] == "OPEN" and later["item_count"] == 0 and later["bought_count"] == 0
    assert later["created_by"] == str(authenticated_user.user_id) and later["created_by_name"]
    assert undated["name"] == "Corner shop" and undated["shop_date"] is None

    response = await client.get(plans_path(created_household), headers = authenticated_user.headers)

    assert response.status_code == 200, response.text
    assert [plan["plan_id"] for plan in response.json()] == [sooner["plan_id"], later["plan_id"], undated["plan_id"]]

# Read

async def test_shopping_check_enough_at_home(
    client,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    created_food_storage
):
    """
    Test
    1. Food that is free at home and covers the amount, with no planned meal needing more, is enough
    2. Amounts are converted to the item's unit
    """

    plan = await create_plan(client, authenticated_user, created_household)
    await add_item(client, authenticated_user, created_household, plan, "Household rice", "0.5", "kg")

    item = (await get_plan(client, authenticated_user, created_household, plan))["items"][0]

    assert item["check"] == {
        "needed_quantity": "0.00",
        "free_quantity": "0.50",
        "reserved_quantity": "0.00",
        "warning": "ENOUGH_AT_HOME"
    }

@pytest.mark.parametrize(("quantity", "warning"), [
    ("2", None),
    ("2.99", None),
    ("3", "MORE_THAN_NEEDED"),
    ("10", "MORE_THAN_NEEDED")
])
async def test_shopping_check_more_than_meals_need(
    client,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    quantity,
    warning
):
    """
    Test
    1. Buying what planned meals need, or a little more, is not warned about
    2. Buying 1.5 times what they need or more is
    """

    await plan_meal_needing_nori(client, authenticated_user, created_household)
    plan = await create_plan(client, authenticated_user, created_household)
    await add_item(client, authenticated_user, created_household, plan, "Nori", quantity, "piece")

    item = (await get_plan(client, authenticated_user, created_household, plan))["items"][0]

    assert item["check"]["needed_quantity"] == "2.00"
    assert item["check"]["warning"] == warning

# Update

async def test_update_shopping_plan_and_items(
    client,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse
):
    """
    Test
    1. A plan can be renamed and its day cleared; only the given fields change
    2. An item's amount and unit can be changed
    """

    plan = await create_plan(client, authenticated_user, created_household)
    item = await add_item(client, authenticated_user, created_household, plan, "Milk", "1", "l")
    path = f"{plans_path(created_household)}/{plan['plan_id']}"

    response = await client.patch(path, headers = authenticated_user.headers, json = {"name": "Sunday shop"})

    assert response.status_code == 200, response.text
    assert response.json()["name"] == "Sunday shop" and response.json()["shop_date"] == day(2)

    response = await client.patch(path, headers = authenticated_user.headers, json = {"shop_date": None})

    assert response.json()["name"] == "Sunday shop" and response.json()["shop_date"] is None

    response = await client.patch(f"{path}/items/{item['shopping_item_id']}", headers = authenticated_user.headers, json = {"quantity": "2272", "unit": "ml"})

    assert response.status_code == 200, response.text
    assert response.json()["planned_quantity"] == "2272.00" and response.json()["unit"] == "ml"

# Delete

async def test_delete_shopping_item_and_plan(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse
):
    """
    Test
    1. An item can be taken off a plan
    2. Deleting a plan removes it and its items, and leaves other plans alone
    """

    plan = await create_plan(client, authenticated_user, created_household)
    other = await create_plan(client, authenticated_user, created_household, "Corner shop")
    milk = await add_item(client, authenticated_user, created_household, plan, "Milk", "1", "l")
    await add_item(client, authenticated_user, created_household, plan, "Eggs", "6", "piece")
    await add_item(client, authenticated_user, created_household, other, "Milk", "1", "l")
    path = f"{plans_path(created_household)}/{plan['plan_id']}"

    response = await client.delete(f"{path}/items/{milk['shopping_item_id']}", headers = authenticated_user.headers)

    assert response.status_code == 204, response.text
    assert [item["name"] for item in (await get_plan(client, authenticated_user, created_household, plan))["items"]] == ["Eggs"]

    response = await client.delete(path, headers = authenticated_user.headers)

    assert response.status_code == 204, response.text
    assert (await client.get(path, headers = authenticated_user.headers)).status_code == 404
    assert await db_connection.fetchval("SELECT COUNT(*) FROM shopping_items WHERE plan_id = $1", UUID(plan["plan_id"])) == 0
    assert len((await get_plan(client, authenticated_user, created_household, other))["items"]) == 1

# Access

# Edge cases

@pytest.mark.parametrize("data", [
    {},
    {"name": ""},
    {"name": "   "},
    {"name": "x" * 101},
    {"name": "Shop", "status": "COMPLETED"}
])
async def test_create_shopping_plan_rejects_invalid_data(
    client,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    data
):
    """
    Test
    1. A plan needs a name of up to 100 characters; status cannot be set directly
    """

    response = await client.post(plans_path(created_household), headers = authenticated_user.headers, json = data)

    assert response.status_code == 422

async def test_add_items_to_shopping_plan(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    created_food_item
):
    """
    Test
    1. Food the household knows is reused, ignoring case
    2. A new food name is added to the household's food
    3. The same food cannot be listed twice on one plan
    """

    plan = await create_plan(client, authenticated_user, created_household)

    rice = await add_item(client, authenticated_user, created_household, plan, "household RICE", "1", "kg")
    nori = await add_item(client, authenticated_user, created_household, plan, "Nori", "10", "piece")

    assert rice["fooditem_id"] == created_food_item["fooditem_id"] and rice["name"] == "Household rice"
    assert rice["planned_quantity"] == "1.00" and rice["unit"] == "kg" and rice["status"] == "PLANNED"
    assert await db_connection.fetchval("SELECT scope_household_id FROM food_items WHERE name = 'Nori'") == created_household.household_id
    assert nori["bought_quantity"] is None and nori["storage_id"] is None

    response = await client.post(
        f"{plans_path(created_household)}/{plan['plan_id']}/items",
        headers = authenticated_user.headers,
        json = {"name": "Household Rice", "quantity": "2", "unit": "kg"}
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "This food is already on the plan. Change its amount instead."

    summary = (await client.get(plans_path(created_household), headers = authenticated_user.headers)).json()[0]

    assert summary["item_count"] == 2

@pytest.mark.parametrize("data", [
    {"name": "Milk", "quantity": "0", "unit": "l"},
    {"name": "Milk", "quantity": "-1", "unit": "l"},
    {"name": "Milk", "quantity": "1.234", "unit": "l"},
    {"name": "Milk", "quantity": "1", "unit": ""},
    {"name": "", "quantity": "1", "unit": "l"},
    {"name": "Milk", "quantity": "1", "unit": "l", "status": "BOUGHT"}
])
async def test_add_shopping_item_rejects_invalid_data(
    client,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    data
):
    """
    Test
    1. An item needs a food name, a positive amount with up to two decimal places and a unit
    """

    plan = await create_plan(client, authenticated_user, created_household)

    response = await client.post(f"{plans_path(created_household)}/{plan['plan_id']}/items", headers = authenticated_user.headers, json = data)

    assert response.status_code == 422

async def test_add_what_planned_meals_need(
    client,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse
):
    """
    Test
    1. The food planned meals still need is added to the plan with the amount they need
    2. Adding it again does not list the same food twice
    """

    await plan_meal_needing_nori(client, authenticated_user, created_household)
    plan = await create_plan(client, authenticated_user, created_household)
    path = f"{plans_path(created_household)}/{plan['plan_id']}/needs"

    response = await client.post(path, headers = authenticated_user.headers, json = {"local_date": day()})

    assert response.status_code == 200, response.text
    assert response.json() == {"added_count": 1}

    response = await client.post(path, headers = authenticated_user.headers, json = {"local_date": day()})

    assert response.json() == {"added_count": 0}

    items = (await get_plan(client, authenticated_user, created_household, plan))["items"]

    assert [(item["name"], item["planned_quantity"], item["unit"]) for item in items] == [("Nori", "2.00", "piece")]

async def test_add_needs_counts_what_is_already_listed(
    client,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse
):
    """
    Test
    1. Each meal's need is added even when two meals need the same food in different units
    2. Food already on the list by hand is counted, and only the rest is added
    """

    base = f"/households/{created_household.household_id}"
    headers = authenticated_user.headers

    for name, quantity, unit, meal_date in (("Bread", "500", "g", day(1)), ("Cake", "1", "kg", day(2))):

        recipe = await client.post(f"{base}/recipes", headers = headers, json = {
            "name": name, "instructions": "Bake.", "servings": 2, "source_type": "USER",
            "ingredients": [{"name": "Strong flour", "quantity": quantity, "unit": unit}]
        })
        meal = await client.post(f"{base}/meals/from-recipe", headers = headers, json = {
            "meal_date": meal_date, "local_date": day(), "meal_type": "DINNER", "recipe_id": recipe.json()["recipe_id"]
        })

        assert meal.status_code == 201, meal.text

    plan = await create_plan(client, authenticated_user, created_household)
    await add_item(client, authenticated_user, created_household, plan, "Strong flour", "100", "g")

    response = await client.post(f"{plans_path(created_household)}/{plan['plan_id']}/needs", headers = headers, json = {"local_date": day()})

    assert response.status_code == 200, response.text
    assert response.json() == {"added_count": 2}

    items = (await get_plan(client, authenticated_user, created_household, plan))["items"]

    assert sorted((item["planned_quantity"], item["unit"]) for item in items) == [("1.00", "kg"), ("100.00", "g"), ("400.00", "g")]

async def test_shopping_check_leaves_out_reserved_food(
    client,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    created_food_allocation
):
    """
    Test
    1. Food reserved for meals does not count as free, so buying more than the rest is not warned about
    """

    plan = await create_plan(client, authenticated_user, created_household)
    await add_item(client, authenticated_user, created_household, plan, "Household rice", "400", "g")

    item = (await get_plan(client, authenticated_user, created_household, plan))["items"][0]

    assert item["check"] == {
        "needed_quantity": "0.00",
        "free_quantity": "300.25",
        "reserved_quantity": "200.00",
        "warning": None
    }

async def test_shopping_check_stocking_up_is_not_warned(
    client,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse
):
    """
    Test
    1. Food the household does not have and no meal needs can be bought without a warning
    2. Without local_date, the plan is returned without checks
    """

    plan = await create_plan(client, authenticated_user, created_household)
    await add_item(client, authenticated_user, created_household, plan, "Flour", "1.5", "kg")

    item = (await get_plan(client, authenticated_user, created_household, plan))["items"][0]

    assert item["check"] == {"needed_quantity": "0.00", "free_quantity": "0.00", "reserved_quantity": "0.00", "warning": None}

    response = await client.get(f"{plans_path(created_household)}/{plan['plan_id']}", headers = authenticated_user.headers)

    assert response.json()["items"][0]["check"] is None

@pytest.mark.parametrize("data", [{}, {"name": None}, {"name": ""}, {"status": "COMPLETED"}])
async def test_update_shopping_plan_rejects_invalid_data(
    client,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    data
):
    """
    Test
    1. An update changes at least one field, and the name cannot be removed
    """

    plan = await create_plan(client, authenticated_user, created_household)

    response = await client.patch(f"{plans_path(created_household)}/{plan['plan_id']}", headers = authenticated_user.headers, json = data)

    assert response.status_code == 422

async def test_missing_shopping_plan_and_item(
    client,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse
):
    """
    Test
    1. A plan or item that does not exist gives Not Found (404)
    """

    plan = await create_plan(client, authenticated_user, created_household)
    path = f"{plans_path(created_household)}/{plan['plan_id']}"
    missing = uuid4()

    assert (await client.get(f"{plans_path(created_household)}/{missing}", headers = authenticated_user.headers)).status_code == 404
    assert (await client.delete(f"{plans_path(created_household)}/{missing}", headers = authenticated_user.headers)).status_code == 404
    assert (await client.patch(f"{path}/items/{missing}", headers = authenticated_user.headers, json = {"quantity": "1", "unit": "l"})).status_code == 404
    assert (await client.delete(f"{path}/items/{missing}", headers = authenticated_user.headers)).status_code == 404
