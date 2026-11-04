from decimal import Decimal
from uuid import UUID

import pytest

from app.integrations.qwen import QwenError
from app.schemas.households.households import HouseholdResponse
from tests.dates import day
from tests.integration.fixtures.types import AuthenticatedUser

# Add @pytest.mark.anyio to all tests for async
pytestmark = pytest.mark.anyio

# The shared stock fixture holds 500.25 g of "Household rice"

def recipe_data(name: str, ingredients: list[dict]) -> dict:

    return {"name": name, "instructions": "Cook and serve.", "servings": 2, "source_type": "USER", "ingredients": ingredients}

# Create

async def test_create_recipe_with_ingredients(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    created_food_item
):
    """
    Test
    1. A recipe can list ingredients with quantities and units
    2. An ingredient the household does not know yet is added as its own food item
    3. A known food is reused rather than duplicated
    """

    response = await client.post(
        f"/households/{created_household.household_id}/recipes",
        headers = authenticated_user.headers,
        json = recipe_data("Rice rolls", [
            {"name": "household rice", "quantity": "300", "unit": "g"},
            {"name": "Nori", "quantity": "2", "unit": "piece", "category": "Seafood"}
        ])
    )

    assert response.status_code == 201, response.text

    body = response.json()

    assert [(item["name"], item["quantity"], item["unit"]) for item in body["ingredients"]] == [("Household rice", "300.00", "g"), ("Nori", "2.00", "piece")]
    assert body["ingredients"][0]["fooditem_id"] == created_food_item["fooditem_id"]
    assert await db_connection.fetchval(
        "SELECT scope_household_id FROM food_items WHERE name = 'Nori'"
    ) == created_household.household_id

    detail = await client.get(f"/households/{created_household.household_id}/recipes/{body['recipe_id']}", headers = authenticated_user.headers)

    assert detail.status_code == 200, detail.text
    assert len(detail.json()["ingredients"]) == 2

# Read

async def test_recipe_matches_rank_by_what_is_at_home(
    client,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    created_food_storage
):
    """
    Test
    1. Recipes the food at home covers fully come before those missing ingredients
    2. Quantities convert between kg and g, and the missing amount is shown
    3. Recipes with no ingredient at home, or no ingredients at all, are not suggested
    """

    base = f"/households/{created_household.household_id}/recipes"
    headers = authenticated_user.headers

    await client.post(base, headers = headers, json = recipe_data("Rice rolls", [
        {"name": "Household rice", "quantity": "300", "unit": "g"},
        {"name": "Nori", "quantity": "2", "unit": "piece"}
    ]))
    await client.post(base, headers = headers, json = recipe_data("Plain rice", [{"name": "Household rice", "quantity": "0.2", "unit": "kg"}]))
    await client.post(base, headers = headers, json = recipe_data("Fish tacos", [{"name": "Cod", "quantity": "300", "unit": "g"}]))
    await client.post(base, headers = headers, json = recipe_data("Toast", []))

    response = await client.get(f"{base}/matches", headers = headers)

    assert response.status_code == 200, response.text

    matches = response.json()

    assert [match["name"] for match in matches] == ["Plain rice", "Rice rolls"]
    assert matches[0]["missing_count"] == 0
    assert matches[0]["ingredients"][0]["available"] == "0.50"
    assert matches[1]["ingredients"][1] | {} == {"name": "Nori", "quantity": "2.00", "unit": "piece", "available": "0.00", "missing": "2.00"}

# Plan a meal from a recipe

async def test_plan_meal_from_recipe_reserves_food_and_lists_what_to_buy(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    created_food_storage
):
    """
    Test
    1. Planning a recipe creates the meal with the recipe and reserves the food at home it needs
    2. Ingredients not at home are returned as missing and appear in the food to buy
    """

    base = f"/households/{created_household.household_id}"
    headers = authenticated_user.headers

    recipe = await client.post(f"{base}/recipes", headers = headers, json = recipe_data("Rice rolls", [
        {"name": "Household rice", "quantity": "300", "unit": "g"},
        {"name": "Nori", "quantity": "2", "unit": "piece"}
    ]))

    response = await client.post(f"{base}/meals/from-recipe", headers = headers, json = {
        "meal_date": day(1), "local_date": day(), "meal_type": "DINNER", "recipe_id": recipe.json()["recipe_id"]
    })

    assert response.status_code == 201, response.text

    plan = response.json()

    assert [(item["name"], item["quantity"]) for item in plan["reserved"]] == [("Household rice", "300.00")]
    assert [(item["name"], item["missing"]) for item in plan["missing"]] == [("Nori", "2.00")]

    meal = await db_connection.fetchrow("SELECT * FROM meals WHERE meal_id = $1", UUID(plan["meal_id"]))
    storage = await db_connection.fetchrow("SELECT * FROM food_storage WHERE storage_id = $1", UUID(created_food_storage["storage_id"]))

    assert meal["description"] == "Rice rolls" and str(meal["recipe_id"]) == recipe.json()["recipe_id"]
    assert storage["allocated_quantity"] == Decimal("300.00")

    needs = await client.get(f"{base}/food/needs", headers = headers, params = {"local_date": day()})

    assert needs.status_code == 200, needs.text
    assert [(need["name"], need["quantity"], need["unit"], need["meals"]) for need in needs.json()] == [("Nori", "2.00", "piece", ["Rice rolls"])]

async def test_choose_recipe_for_a_meal_saves_the_idea_and_reserves_what_is_still_needed(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    created_food_storage,
    created_meal
):
    """
    Test
    1. An AI idea chosen for a planned meal becomes a household recipe linked to that meal
    2. Food already reserved for the meal counts, so only the rest is reserved
    3. The meal keeps its own name
    """

    base = f"/households/{created_household.household_id}"
    headers = authenticated_user.headers
    meal_id = created_meal["meal_id"]

    await client.post(f"{base}/meals/{meal_id}/allocations", headers = headers, json = {"storage_id": created_food_storage["storage_id"], "allocated_quantity": "100"})

    response = await client.post(f"{base}/meals/{meal_id}/recipe", headers = headers, json = {
        "local_date": day(),
        "recipe": {**recipe_data("Rice porridge", [{"name": "Household rice", "quantity": "300", "unit": "g"}]), "source_type": "AI"}
    })

    assert response.status_code == 200, response.text
    assert [(item["name"], item["quantity"]) for item in response.json()["reserved"]] == [("Household rice", "200.00")]

    meal = await db_connection.fetchrow("SELECT * FROM meals WHERE meal_id = $1", UUID(meal_id))

    assert str(meal["recipe_id"]) == response.json()["recipe_id"] and meal["description"] == "Chicken rice"
    assert await db_connection.fetchval("SELECT source_type FROM recipes WHERE recipe_id = $1", meal["recipe_id"]) == "AI"
    assert await db_connection.fetchval("SELECT allocated_quantity FROM food_storage WHERE storage_id = $1", UUID(created_food_storage["storage_id"])) == Decimal("300.00")

async def test_plan_meal_rolls_back_when_food_is_taken_meanwhile(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    created_food_storage,
    created_meal
):
    """
    Test
    1. Planning never reserves more than is free
    2. If nothing at home is free, the meal is still planned and everything shows as to buy
    3. A past date is rejected and nothing is saved
    """

    base = f"/households/{created_household.household_id}"
    headers = authenticated_user.headers

    # Another meal already holds all the rice
    await client.post(f"{base}/meals/{created_meal['meal_id']}/allocations", headers = headers, json = {"storage_id": created_food_storage["storage_id"], "allocated_quantity": "500.25"})
    recipe = await client.post(f"{base}/recipes", headers = headers, json = recipe_data("Rice bowl", [{"name": "Household rice", "quantity": "200", "unit": "g"}]))

    response = await client.post(f"{base}/meals/from-recipe", headers = headers, json = {
        "meal_date": day(1), "local_date": day(), "meal_type": "DINNER", "recipe_id": recipe.json()["recipe_id"]
    })

    assert response.status_code == 201, response.text
    assert response.json()["reserved"] == []
    assert response.json()["missing"][0]["missing"] == "200.00"

    past = await client.post(f"{base}/meals/from-recipe", headers = headers, json = {
        "meal_date": day(-1), "local_date": day(), "meal_type": "DINNER", "recipe_id": recipe.json()["recipe_id"]
    })

    assert past.status_code == 422, past.text
    assert await db_connection.fetchval("SELECT COUNT(*) FROM meals") == 2

# Members' wishes

async def test_meal_wishes_are_catered_for_or_declined(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
    another_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    created_food_storage,
    created_meal
):
    """
    Test
    1. Any member can say what they would like for a planned meal, and everyone sees it with their name
    2. Wishes are only for meals still to come
    3. Choosing a recipe that caters for a wish accepts it, once, and only on its own meal
    4. A wish that cannot be met is declined by the member who asked or the owner
    """

    base = f"/households/{created_household.household_id}"
    owner = authenticated_user.headers
    meal_id = created_meal["meal_id"]

    await db_connection.execute(
        "INSERT INTO household_memberships (household_id, user_id, role, status) VALUES ($1, $2, 'MEMBER', 'ACTIVE')",
        created_household.household_id,
        another_user.user_id
    )

    beef = await client.post(f"{base}/meals/{meal_id}/suggestions", headers = another_user.headers, json = {"local_date": day(), "description": "Beef"})
    soup = await client.post(f"{base}/meals/{meal_id}/suggestions", headers = owner, json = {"local_date": day(), "description": "Soup"})

    assert beef.status_code == 201, beef.text
    assert (beef.json()["meal_type"], beef.json()["meal_date"], beef.json()["meal_description"]) == ("DINNER", day(1), "Chicken rice")

    listed = await client.get(f"{base}/meals/{meal_id}/suggestions", headers = owner)
    upcoming = await client.get(f"{base}/meal-suggestions", headers = owner, params = {"local_date": day()})

    assert [(item["description"], item["user_name"], item["status"]) for item in listed.json()] == [("Beef", "Another Member", "OPEN"), ("Soup", "Noel", "OPEN")]
    assert [item["description"] for item in upcoming.json()] == ["Beef", "Soup"]

    past_meal = await client.post(f"{base}/meals", headers = owner, json = {"meal_date": day(), "local_date": day(), "meal_type": "LUNCH", "description": "Lunch"})
    later = await client.post(f"{base}/meals/{past_meal.json()['meal_id']}/suggestions", headers = owner, json = {"local_date": day(1), "description": "Toast"})

    assert later.status_code == 422, later.text

    choice = {
        "local_date": day(), "suggestion_ids": [beef.json()["suggestion_id"]],
        "recipe": {**recipe_data("Beef rice", [{"name": "Beef", "quantity": "300", "unit": "g"}]), "source_type": "AI"}
    }
    wrong_meal = await client.post(f"{base}/meals/{past_meal.json()['meal_id']}/recipe", headers = owner, json = choice)

    assert wrong_meal.status_code == 422, wrong_meal.text

    first = await client.post(f"{base}/meals/{meal_id}/recipe", headers = owner, json = choice)
    second = await client.post(f"{base}/meals/{meal_id}/recipe", headers = owner, json = choice)

    assert first.status_code == 200, first.text
    assert [item["name"] for item in first.json()["missing"]] == ["Beef"]
    assert second.status_code == 409, second.text

    accepted = await db_connection.fetchrow("SELECT * FROM meal_suggestions WHERE suggestion_id = $1", UUID(beef.json()["suggestion_id"]))

    assert accepted["status"] == "ACCEPTED" and str(accepted["recipe_id"]) == first.json()["recipe_id"]

    denied = await client.post(f"{base}/meal-suggestions/{soup.json()['suggestion_id']}/decline", headers = another_user.headers)
    allowed = await client.post(f"{base}/meal-suggestions/{soup.json()['suggestion_id']}/decline", headers = owner)

    assert denied.status_code == 403, denied.text
    assert allowed.status_code == 204, allowed.text
    assert (await client.get(f"{base}/meal-suggestions", headers = owner, params = {"local_date": day()})).json() == []
    assert [item["status"] for item in (await client.get(f"{base}/meals/{meal_id}/suggestions", headers = owner)).json()] == ["ACCEPTED", "DECLINED"]

# AI Helper ideas

async def test_recipe_ideas_to_use_up_food_are_checked_against_stock(
    client,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    created_food_storage,
    created_meal,
    update_provider
):
    """
    Test
    1. Without a wish, AI Helper is asked to use up the free food for that meal, leaving out ideas already turned down
    2. Each idea shows what is at home and what to buy, worked out from the real stock
    3. Ideas using nothing from home, or already turned down, are left out
    """

    base = f"/households/{created_household.household_id}"
    headers = authenticated_user.headers

    update_provider.create_json_response.return_value = {"ideas": [
        {"name": "Rice soup", "instructions": "Simmer the rice.", "servings": 2, "reason": "Uses the rice at home.",
         "ingredients": [{"name": "Household rice", "quantity": "150", "unit": "g"}, {"name": "Ginger", "quantity": "1", "unit": "piece"}]},
        {"name": "Fruit salad", "instructions": "Chop and mix.", "servings": 2, "reason": "Fresh.",
         "ingredients": [{"name": "Mango", "quantity": "1", "unit": "piece"}]},
        {"name": "Rice bowl", "instructions": "Serve rice.", "servings": 1, "reason": "Simple.",
         "ingredients": [{"name": "Household rice", "quantity": "100", "unit": "g"}]}
    ]}

    response = await client.post(f"{base}/recipes/ideas", headers = headers, json = {
        "meal_id": created_meal["meal_id"], "local_date": day(), "exclude": ["Rice bowl"]
    })

    assert response.status_code == 200, response.text

    ideas = response.json()

    assert [idea["name"] for idea in ideas] == ["Rice soup"]
    assert ideas[0]["source_type"] == "AI" and ideas[0]["reason"] == "Uses the rice at home."
    assert [(item["name"], item["missing"]) for item in ideas[0]["ingredients"]] == [("Household rice", "0.00"), ("Ginger", "1.00")]
    assert [(item["name"], item["quantity"], item["unit"]) for item in ideas[0]["ingredients_to_save"]] == [("Household rice", "150", "g"), ("Ginger", "1", "piece")]

    context = update_provider.create_json_response.await_args.kwargs["user_prompt"]

    assert '"goal":"use_up_food"' in context and '"type":"dinner"' in context and '"name":"Chicken rice"' in context
    assert "Household rice" in context and "Rice bowl" in context
    assert created_food_storage["storage_id"] not in context

async def test_recipe_ideas_cater_for_as_many_wishes_as_possible(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
    another_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    created_food_storage,
    created_meal,
    update_provider
):
    """
    Test
    1. AI Helper gets the meal's open wishes, numbered and without who asked
    2. Each idea says which wishes it caters for; ideas meeting none, or naming unknown wishes only, are left out
    3. Ideas for wishes are kept even when everything has to be bought
    4. Choosing an idea for the meal accepts every wish it caters for
    5. Once no wish is open, there is nothing to cater for
    """

    base = f"/households/{created_household.household_id}"
    headers = authenticated_user.headers
    meal_id = created_meal["meal_id"]

    await db_connection.execute(
        "INSERT INTO household_memberships (household_id, user_id, role, status) VALUES ($1, $2, 'MEMBER', 'ACTIVE')",
        created_household.household_id,
        another_user.user_id
    )

    beef = await client.post(f"{base}/meals/{meal_id}/suggestions", headers = another_user.headers, json = {"description": "Beef", "local_date": day()})
    spicy = await client.post(f"{base}/meals/{meal_id}/suggestions", headers = headers, json = {"description": "Something spicy", "local_date": day()})
    request = {"meal_id": meal_id, "local_date": day(), "goal": "MEMBER_WISHES"}

    update_provider.create_json_response.return_value = {"ideas": [
        {"name": "Spicy beef stew", "instructions": "Stew the beef with chilli.", "servings": 2, "reason": "Beef, and spicy.",
         "ingredients": [{"name": "Beef", "quantity": "500", "unit": "g"}], "wishes_met": [2, 1]},
        {"name": "Plain rice", "instructions": "Boil.", "servings": 2, "reason": "Simple.",
         "ingredients": [{"name": "Household rice", "quantity": "100", "unit": "g"}], "wishes_met": []},
        {"name": "Mystery dish", "instructions": "Cook.", "servings": 2, "reason": "Unknown.",
         "ingredients": [{"name": "Household rice", "quantity": "100", "unit": "g"}], "wishes_met": [7]}
    ]}

    response = await client.post(f"{base}/recipes/ideas", headers = headers, json = request)

    assert response.status_code == 200, response.text

    ideas = response.json()

    assert [(idea["name"], idea["missing_count"]) for idea in ideas] == [("Spicy beef stew", 1)]
    assert ideas[0]["caters_for"] == [beef.json()["suggestion_id"], spicy.json()["suggestion_id"]]

    context = update_provider.create_json_response.await_args.kwargs["user_prompt"]

    assert '"goal":"member_wishes"' in context
    assert '{"number":1,"wish":"Beef"}' in context and '{"number":2,"wish":"Something spicy"}' in context
    assert "Another Member" not in context

    chosen = await client.post(f"{base}/meals/{meal_id}/recipe", headers = headers, json = {
        "local_date": day(),
        "recipe": {"name": ideas[0]["name"], "instructions": ideas[0]["instructions"], "servings": 2, "source_type": "AI", "ingredients": ideas[0]["ingredients_to_save"]},
        "suggestion_ids": ideas[0]["caters_for"]
    })

    assert chosen.status_code == 200, chosen.text
    assert [wish["status"] for wish in (await client.get(f"{base}/meals/{meal_id}/suggestions", headers = headers)).json()] == ["ACCEPTED", "ACCEPTED"]

    nothing_open = await client.post(f"{base}/recipes/ideas", headers = headers, json = request)

    assert nothing_open.status_code == 409, nothing_open.text

async def test_general_recipe_ideas(
    client,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    created_food_storage,
    update_provider
):
    """
    Test
    1. Without a meal, AI Helper suggests general recipes for what the member fancies
    2. Without a request either, the ideas use up food at home
    3. Members' wishes need their meal
    """

    base = f"/households/{created_household.household_id}"
    headers = authenticated_user.headers

    update_provider.create_json_response.return_value = {"ideas": [
        {"name": "Beef fried rice", "instructions": "Fry it.", "servings": 2, "reason": "Beef with the rice at home.",
         "ingredients": [{"name": "Beef", "quantity": "200", "unit": "g"}, {"name": "Household rice", "quantity": "200", "unit": "g"}]}
    ]}

    fancy = await client.post(f"{base}/recipes/ideas", headers = headers, json = {"local_date": day(), "request": "Something with beef"})

    assert fancy.status_code == 200, fancy.text
    assert [idea["name"] for idea in fancy.json()] == ["Beef fried rice"]

    context = update_provider.create_json_response.await_args.kwargs["user_prompt"]

    assert '"goal":"request"' in context and '"request":"Something with beef"' in context and '"meal"' not in context

    general = await client.post(f"{base}/recipes/ideas", headers = headers, json = {"local_date": day()})

    assert general.status_code == 200, general.text
    assert '"goal":"use_up_food"' in update_provider.create_json_response.await_args.kwargs["user_prompt"]

    no_meal = await client.post(f"{base}/recipes/ideas", headers = headers, json = {"local_date": day(), "goal": "MEMBER_WISHES"})

    assert no_meal.status_code == 422, no_meal.text

async def test_recipe_ideas_can_suggest_saved_recipes(
    client,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    created_food_storage,
    update_provider
):
    """
    Test
    1. AI Helper is told the household's saved recipes that have ingredients
    2. A saved recipe it suggests comes back as that recipe, with its own ingredients and id
    """

    base = f"/households/{created_household.household_id}"
    headers = authenticated_user.headers

    saved = await client.post(f"{base}/recipes", headers = headers, json = recipe_data("Rice rolls", [{"name": "Household rice", "quantity": "300", "unit": "g"}]))
    await client.post(f"{base}/recipes", headers = headers, json = recipe_data("Plain toast", []))

    update_provider.create_json_response.return_value = {"ideas": [
        {"name": "rice rolls", "instructions": "Something else.", "servings": 4, "reason": "Your own recipe uses the rice.",
         "ingredients": [{"name": "Household rice", "quantity": "1", "unit": "kg"}]}
    ]}

    response = await client.post(f"{base}/recipes/ideas", headers = headers, json = {"local_date": day()})

    assert response.status_code == 200, response.text

    idea = response.json()[0]

    assert (idea["recipe_id"], idea["name"], idea["source_type"], idea["reason"]) == (saved.json()["recipe_id"], "Rice rolls", "USER", "Your own recipe uses the rice.")
    assert [(item["name"], item["quantity"]) for item in idea["ingredients"]] == [("Household rice", "300.00")]
    assert idea["ingredients_to_save"] == []

    context = update_provider.create_json_response.await_args.kwargs["user_prompt"]

    assert '"saved_recipes":["Rice rolls"]' in context

@pytest.mark.parametrize(("provider_result", "status_code"), [
    (QwenError("provider down"), 503),
    ({"ideas": [{"name": "No ingredients", "instructions": "x", "servings": 1, "reason": "x", "ingredients": []}]}, 502)
])
async def test_recipe_ideas_report_provider_failures(
    client,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    created_food_storage,
    created_meal,
    update_provider,
    provider_result,
    status_code
):
    """
    Test
    1. An unavailable provider and invalid ideas give recoverable errors without provider details
    """

    if isinstance(provider_result, Exception):
        update_provider.create_json_response.side_effect = provider_result
    else:
        update_provider.create_json_response.return_value = provider_result

    response = await client.post(
        f"/households/{created_household.household_id}/recipes/ideas",
        headers = authenticated_user.headers,
        json = {"meal_id": created_meal["meal_id"], "local_date": day()}
    )

    assert response.status_code == status_code, response.text
    assert "provider down" not in response.text

async def test_food_needs_include_stock_below_reservations(
    client,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    created_food_storage,
    created_meal
):
    """
    Test
    1. Stock used below what meals reserved from it shows as food to buy, with the meal named
    """

    base = f"/households/{created_household.household_id}"
    headers = authenticated_user.headers

    await client.post(f"{base}/meals/{created_meal['meal_id']}/allocations", headers = headers, json = {"storage_id": created_food_storage["storage_id"], "allocated_quantity": "400"})
    await client.post(f"{base}/food/storage/{created_food_storage['storage_id']}/consume", headers = headers, json = {"quantity": "300"})

    response = await client.get(f"{base}/food/needs", headers = headers, params = {"local_date": day()})

    assert response.status_code == 200, response.text
    assert [(need["name"], need["quantity"], need["meals"]) for need in response.json()] == [("Household rice", "199.75", ["Chicken rice"])]

async def test_food_needs_leave_out_food_that_is_still_free(
    client,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    created_food_storage,
    created_meal,
    created_recipe
):
    """
    Test
    1. A planned meal's ingredient that is at home and still free needs reserving, not buying
    2. Only the part not at home is listed
    """

    base = f"/households/{created_household.household_id}"
    headers = authenticated_user.headers

    recipe = await client.post(f"{base}/recipes", headers = headers, json = recipe_data("Big rice", [{"name": "Household rice", "quantity": "600", "unit": "g"}]))
    await client.post(f"{base}/meals", headers = headers, json = {"meal_date": day(1), "local_date": day(), "meal_type": "LUNCH", "description": "Big rice", "recipe_id": recipe.json()["recipe_id"]})

    response = await client.get(f"{base}/food/needs", headers = headers, params = {"local_date": day()})

    assert response.status_code == 200, response.text
    assert [(need["name"], need["quantity"]) for need in response.json()] == [("Household rice", "99.75")]
