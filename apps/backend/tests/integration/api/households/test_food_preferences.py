
import pytest

from app.schemas.households.households import HouseholdResponse
from tests.integration.fixtures.types import AuthenticatedUser
from uuid import uuid4
from app.services.households.preferences import is_food_named
from tests.dates import day

# Add @pytest.mark.anyio to all tests for async
pytestmark = pytest.mark.anyio

async def join(db_connection, household: HouseholdResponse, user: AuthenticatedUser) -> None:

    await db_connection.execute(
        "INSERT INTO household_memberships (household_id, user_id, role, status) VALUES ($1, $2, 'MEMBER', 'ACTIVE')",
        household.household_id,
        user.user_id
    )

async def save_preferences(client, user: AuthenticatedUser, **data) -> dict:

    response = await client.put("/users/me/food-preferences", headers = user.headers, json = data)

    assert response.status_code == 200, response.text

    return response.json()

# Update

async def test_save_food_preferences_and_share_them(
    client,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse
):
    """
    Test
    1. Diets, allergies, foods to avoid and a note are saved on the profile
    2. Repeated names are kept once, and a food listed as an allergy is not also kept to avoid
    3. Sharing is chosen per household and can be turned off again
    """

    saved = await save_preferences(
        client,
        authenticated_user,
        diets = ["VEGETARIAN", "LOW_SALT", "VEGETARIAN"],
        allergies = [" Peanuts ", "peanuts"],
        avoids = ["Mushrooms", "PEANUTS"],
        notes = "  ",
        shared_household_ids = [str(created_household.household_id)]
    )

    assert saved == {
        "diets": ["VEGETARIAN", "LOW_SALT"],
        "allergies": ["Peanuts"],
        "avoids": ["Mushrooms"],
        "notes": None,
        "shared_household_ids": [str(created_household.household_id)]
    }

    households = await client.get("/households", headers = authenticated_user.headers)

    assert households.json()[0]["shares_food_preferences"] is True

    saved = await save_preferences(client, authenticated_user, allergies = ["Peanuts"], notes = "No spicy food")

    assert saved["shared_household_ids"] == []
    assert saved["diets"] == [] and saved["notes"] == "No spicy food"

# Read: the household's view

async def test_household_sees_only_shared_preferences(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
    another_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    another_household: HouseholdResponse
):
    """
    Test
    1. A household sees the preferences of members who share them with it, with their names
    2. A member who keeps theirs private is not listed
    3. Sharing with one household does not share with another
    4. People outside the household cannot read them
    """

    await join(db_connection, created_household, another_user)
    await save_preferences(client, authenticated_user, diets = ["DIGEST_FRIENDLY"], shared_household_ids = [str(created_household.household_id)])
    await save_preferences(client, another_user, allergies = ["Shellfish"], shared_household_ids = [str(another_household.household_id)])

    response = await client.get(f"/households/{created_household.household_id}/food-preferences", headers = another_user.headers)

    assert response.status_code == 200, response.text
    assert [(member["user_id"], member["diets"], member["allergies"]) for member in response.json()] == [(str(authenticated_user.user_id), ["DIGEST_FRIENDLY"], [])]
    assert response.json()[0]["user_name"]

    other = await client.get(f"/households/{another_household.household_id}/food-preferences", headers = another_user.headers)

    assert [member["allergies"] for member in other.json()] == [["Shellfish"]]

    outside = await client.get(f"/households/{another_household.household_id}/food-preferences", headers = authenticated_user.headers)

    assert outside.status_code in (403, 404)

# AI Helper

# Matching food names

# Edge cases

async def test_food_preferences_start_empty_and_private(
    client,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse
):
    """
    Test
    1. A user has no preferences until they save some
    2. Nothing is shared with a household by default
    """

    response = await client.get("/users/me/food-preferences", headers = authenticated_user.headers)

    assert response.status_code == 200, response.text
    assert response.json() == {"diets": [], "allergies": [], "avoids": [], "notes": None, "shared_household_ids": []}

    households = await client.get("/households", headers = authenticated_user.headers)

    assert households.json()[0]["shares_food_preferences"] is False

@pytest.mark.parametrize("data", [
    {"diets": ["KETO"]},
    {"allergies": [""]},
    {"allergies": ["x" * 61]},
    {"notes": "x" * 201},
    {"likes": ["Pasta"]}
])
async def test_save_food_preferences_rejects_invalid_values(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
    data
):
    """
    Test
    1. Only the listed diets, short food names and notes are accepted
    2. Nothing is saved
    """

    response = await client.put("/users/me/food-preferences", headers = authenticated_user.headers, json = data)

    assert response.status_code == 422
    assert await db_connection.fetchval("SELECT COUNT(*) FROM user_food_preferences") == 0

async def test_preferences_cannot_be_shared_with_another_household(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    another_household: HouseholdResponse
):
    """
    Test
    1. Preferences can only be shared with the user's own households
    2. Nothing is saved when one is not theirs
    """

    for household_id in (another_household.household_id, uuid4()):

        response = await client.put("/users/me/food-preferences", headers = authenticated_user.headers, json = {
            "allergies": ["Peanuts"], "shared_household_ids": [str(created_household.household_id), str(household_id)]
        })

        assert response.status_code == 404

    assert await db_connection.fetchval("SELECT COUNT(*) FROM user_food_preferences") == 0
    assert await db_connection.fetchval("SELECT COUNT(*) FROM household_memberships WHERE shares_food_preferences") == 0

async def test_recipe_ideas_respect_shared_preferences(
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
    1. AI Helper is given the shared preferences of those who may eat the meal, without names
    2. Someone who is not eating at home, or keeps their preferences private, is left out
    3. An idea with a food someone eating is allergic to is never shown
    4. Each idea shows which allergies were checked, which avoided foods it has and which diets were asked for
    """

    base = f"/households/{created_household.household_id}"
    await join(db_connection, created_household, another_user)
    await save_preferences(client, authenticated_user, diets = ["WEIGHT_LOSS"], allergies = ["Peanuts"], avoids = ["Rice"], shared_household_ids = [str(created_household.household_id)])
    await save_preferences(client, another_user, allergies = ["Rice"], shared_household_ids = [str(created_household.household_id)])

    away = await client.put(f"{base}/meals/{created_meal['meal_id']}/attendance/me", headers = another_user.headers, json = {"attendance_status": "NOT_ATTENDING"})

    assert away.status_code == 200, away.text

    update_provider.create_json_response.return_value = {"ideas": [
        {"name": "Satay rice", "instructions": "Cook.", "servings": 2, "reason": "Uses rice.",
         "ingredients": [{"name": "Household rice", "quantity": "100", "unit": "g"}, {"name": "Peanut butter", "quantity": "2", "unit": "tbsp"}]},
        {"name": "Rice soup", "instructions": "Simmer.", "servings": 2, "reason": "Light.",
         "ingredients": [{"name": "Household rice", "quantity": "100", "unit": "g"}]}
    ]}

    response = await client.post(f"{base}/recipes/ideas", headers = authenticated_user.headers, json = {"meal_id": created_meal["meal_id"], "local_date": day()})

    assert response.status_code == 200, response.text
    assert [idea["name"] for idea in response.json()] == ["Rice soup"]

    # Each idea says what was checked: allergies confirmed absent, avoided foods it still has, diets asked for
    idea = response.json()[0]

    assert (idea["allergies_checked"], idea["avoids_found"], idea["diets_considered"]) == (["Peanuts"], ["Rice"], ["WEIGHT_LOSS"])

    context = update_provider.create_json_response.await_args.kwargs["user_prompt"]

    assert '"food_preferences":[{"diets":["weight_loss"],"allergies":["Peanuts"],"avoid":["Rice"]}]' in context
    assert str(authenticated_user.user_id) not in context

    # Without a meal, everyone who shares counts
    response = await client.post(f"{base}/recipes/ideas", headers = authenticated_user.headers, json = {"local_date": day()})

    assert response.status_code == 200, response.text
    assert response.json() == []
    assert '"allergies":["Rice"]' in update_provider.create_json_response.await_args.kwargs["user_prompt"]

async def test_wishes_for_an_allergy_food_are_not_sent_to_ai_helper(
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
    1. A wish naming a food someone eating is allergic to is left out of what AI Helper is asked
    2. The other wishes are still catered for, numbered as sent
    3. When every wish has such a food, AI Helper is not asked and the member is told why
    """

    base = f"/households/{created_household.household_id}"
    meal_id = created_meal["meal_id"]
    await join(db_connection, created_household, another_user)
    await save_preferences(client, another_user, allergies = ["Peanuts"], shared_household_ids = [str(created_household.household_id)])

    peanuts = await client.post(f"{base}/meals/{meal_id}/suggestions", headers = authenticated_user.headers, json = {"local_date": day(), "description": "Something with peanuts"})
    soup = await client.post(f"{base}/meals/{meal_id}/suggestions", headers = authenticated_user.headers, json = {"local_date": day(), "description": "Soup"})

    update_provider.create_json_response.return_value = {"ideas": [
        {"name": "Rice soup", "instructions": "Simmer.", "servings": 2, "reason": "Soup.", "wishes_met": [1],
         "ingredients": [{"name": "Household rice", "quantity": "100", "unit": "g"}]}
    ]}

    response = await client.post(f"{base}/recipes/ideas", headers = authenticated_user.headers, json = {"meal_id": meal_id, "goal": "MEMBER_WISHES", "local_date": day()})

    assert response.status_code == 200, response.text
    assert response.json()[0]["caters_for"] == [soup.json()["suggestion_id"]]

    context = update_provider.create_json_response.await_args.kwargs["user_prompt"]

    assert '"wishes":[{"number":1,"wish":"Soup"}]' in context and "Something with peanuts" not in context

    declined = await client.post(f"{base}/meal-suggestions/{soup.json()['suggestion_id']}/decline", headers = authenticated_user.headers)

    assert declined.status_code == 204, declined.text

    calls = update_provider.create_json_response.await_count
    response = await client.post(f"{base}/recipes/ideas", headers = authenticated_user.headers, json = {"meal_id": meal_id, "goal": "MEMBER_WISHES", "local_date": day()})

    assert response.status_code == 409
    assert response.json()["detail"].startswith("Every wish for this meal has a food someone eating is allergic to")
    assert update_provider.create_json_response.await_count == calls
    assert peanuts.status_code == 201

@pytest.mark.parametrize(("food", "preference", "expected"), [
    ("Peanut butter", "Peanuts", True),
    ("Peanut butter", "peanut", True),
    ("Cherry tomatoes", "Tomato", True),
    ("Raspberries", "raspberry", True),
    ("Milk", "Coconut milk", False),
    ("Swiss cheese", "Cheese", True),
    ("Rice", "Rice noodles", False),
    ("Tomato", "", False)
])
def test_food_names_match_preferences(food, preference, expected):
    """
    Test
    1. A preference matches a food when every word of it, in singular form, is in the food's name
    """

    assert is_food_named(food, preference) is expected
