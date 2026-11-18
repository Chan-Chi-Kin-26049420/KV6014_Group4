from decimal import Decimal
from uuid import UUID

import pytest

from app.schemas.households.households import HouseholdResponse
from tests.integration.fixtures.types import AuthenticatedUser
from tests.dates import day
from uuid import uuid4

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
        "meal_date": day(1),
        "local_date": day(),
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
    assert record["meal_date"].isoformat() == day(1)
    assert record["meal_type"] == "DINNER"
    assert record["description"] == "Chicken rice"
    assert record["remarks"] == "Prepare at 7 pm"
    assert record["status"] == "PLANNED"

# Read

async def test_get_meals_by_household_id(
    client,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    created_meal,
    created_meal_attendance,
    another_household_meal
):
    """
    Test
    1. The meal list contains the household's meal with how many people are eating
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
        "meal_date": day(1),
        "meal_type": "DINNER",
        "description": "Chicken rice",
        "remarks": None,
        "status": "PLANNED",
        "attending_count": 1
    }]

# Update

@pytest.fixture
async def todays_meal(client, authenticated_user: AuthenticatedUser, created_household: HouseholdResponse, created_food_storage):

    base = f"/households/{created_household.household_id}"

    meal = await client.post(
        f"{base}/meals",
        headers = authenticated_user.headers,
        json = {"meal_date": day(), "local_date": day(), "meal_type": "DINNER", "description": "Rice bowl"}
    )
    assert meal.status_code == 201, meal.text

    path = f"{base}/meals/{meal.json()['meal_id']}/allocations"
    reserved = await client.patch(
        path,
        headers = authenticated_user.headers,
        json = {"allocations": [{"storage_id": created_food_storage["storage_id"], "allocated_quantity": "200.00"}]}
    )
    assert reserved.status_code == 200, reserved.text

    allocations = await client.get(path, headers = authenticated_user.headers)

    return {"meal": meal.json(), "allocation": allocations.json()[0]}

@pytest.mark.parametrize(("used", "stock_after", "allocation_status"), [
    ("150", Decimal("350.25"), "CONSUMED"),
    ("250", Decimal("250.25"), "CONSUMED"),
    ("0", Decimal("500.25"), "RELEASED")
])
async def test_complete_meal_records_food_used(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    created_food_storage,
    todays_meal,
    used,
    stock_after,
    allocation_status
):
    """
    Test
    1. Finishing a meal marks it completed
    2. The amount actually used, more or less than reserved, comes off the stock
    3. Its reservation is settled: consumed when food was used, released when none was
    """

    meal_id = todays_meal["meal"]["meal_id"]
    allocation_id = todays_meal["allocation"]["allocation_id"]

    response = await client.post(
        f"/households/{created_household.household_id}/meals/{meal_id}/complete",
        headers = authenticated_user.headers,
        json = {"local_date": day(), "used": [{"allocation_id": allocation_id, "quantity": used}]}
    )

    assert response.status_code == 200, response.text
    assert response.json()["status"] == "COMPLETED"

    storage = await db_connection.fetchrow("SELECT * FROM food_storage WHERE storage_id = $1", UUID(created_food_storage["storage_id"]))
    allocation = await db_connection.fetchrow("SELECT * FROM food_allocations WHERE allocation_id = $1", UUID(allocation_id))

    assert storage["current_quantity"] == stock_after
    assert storage["allocated_quantity"] == Decimal("0")
    assert allocation["status"] == allocation_status

    consumed = await db_connection.fetchval(
        "SELECT COUNT(*) FROM food_history WHERE storage_id = $1 AND event_type = 'CONSUMED'",
        UUID(created_food_storage["storage_id"])
    )

    assert consumed == (0 if used == "0" else 1)

    completed = await db_connection.fetchval(
        "SELECT COUNT(*) FROM meal_changes WHERE meal_id = $1 AND change_type = 'COMPLETED'",
        UUID(meal_id)
    )

    assert completed == 1

# Edge cases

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
            "meal_date": day(1),
            "local_date": day(),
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

@pytest.mark.parametrize(("meal_date", "local_date", "detail"), [
    (-1, 0, "Meals cannot be planned for a past date"),
    (0, -5, "Check the date on your device")
])
async def test_create_meal_rejects_past_dates(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    meal_date,
    local_date,
    detail
):
    """
    Test
    1. A meal cannot be planned for a date before the user's today
    2. A device date far from the server's date is rejected, so past dates cannot slip through
    """

    response = await client.post(
        f"/households/{created_household.household_id}/meals",
        headers = authenticated_user.headers,
        json = {"meal_date": day(meal_date), "local_date": day(local_date), "meal_type": "LUNCH", "description": "Soup"}
    )

    assert response.status_code == 422, response.text
    assert response.json()["detail"] == detail
    assert await db_connection.fetchval("SELECT COUNT(*) FROM meals") == 0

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
    assert body["meal_date"] == day(1)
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

async def test_complete_meal_rejects_unfinished_or_closed_meals(
    client,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    created_meal,
    todays_meal
):
    """
    Test
    1. A meal planned for a later day cannot be marked finished yet
    2. A finished meal cannot be finished again
    """

    base = f"/households/{created_household.household_id}/meals"

    tomorrow = await client.post(f"{base}/{created_meal['meal_id']}/complete", headers = authenticated_user.headers, json = {"local_date": day(), "used": []})

    assert tomorrow.status_code == 409, tomorrow.text
    assert tomorrow.json()["detail"] == "A meal can be marked finished on or after its day"

    data = {"local_date": day(), "used": [{"allocation_id": todays_meal["allocation"]["allocation_id"], "quantity": "0"}]}
    first = await client.post(f"{base}/{todays_meal['meal']['meal_id']}/complete", headers = authenticated_user.headers, json = data)
    second = await client.post(f"{base}/{todays_meal['meal']['meal_id']}/complete", headers = authenticated_user.headers, json = data)

    assert first.status_code == 200, first.text
    assert second.status_code == 409, second.text
    assert second.json()["detail"] == "Only a planned meal can be marked finished"

async def test_complete_meal_requires_every_reservation(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    todays_meal
):
    """
    Test
    1. Finishing a meal must account for each of its reservations
    2. A rejected request changes nothing
    """

    meal_id = todays_meal["meal"]["meal_id"]

    response = await client.post(
        f"/households/{created_household.household_id}/meals/{meal_id}/complete",
        headers = authenticated_user.headers,
        json = {"local_date": day(), "used": []}
    )

    assert response.status_code == 409, response.text
    assert await db_connection.fetchval("SELECT status FROM meals WHERE meal_id = $1", UUID(meal_id)) == "PLANNED"
    assert await db_connection.fetchval("SELECT status FROM food_allocations WHERE meal_id = $1", UUID(meal_id)) == "ACTIVE"
