import pytest

from app.schemas.households.households import HouseholdResponse
from tests.integration.fixtures.types import AuthenticatedUser
from tests.dates import day

# Create

@pytest.fixture
async def created_recipe(client, authenticated_user: AuthenticatedUser, created_household: HouseholdResponse):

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

    return response.json()

@pytest.fixture
async def another_household_recipe(client, another_user: AuthenticatedUser, another_household: HouseholdResponse):

    response = await client.post(
        f"/households/{another_household.household_id}/recipes",
        headers = another_user.headers,
        json = {
            "name": "Vegetable rice",
            "instructions": "Cook the vegetables and serve with rice.",
            "servings": 2,
            "source_type": "USER"
        }
    )

    assert response.status_code == 201

    return response.json()

@pytest.fixture
async def created_meal(client, authenticated_user: AuthenticatedUser, created_household: HouseholdResponse):

    response = await client.post(
        f"/households/{created_household.household_id}/meals",
        headers = authenticated_user.headers,
        json = {
            "meal_date": day(1),
            "local_date": day(),
            "meal_type": "DINNER",
            "description": "Chicken rice"
        }
    )

    assert response.status_code == 201

    return response.json()

@pytest.fixture
async def another_household_meal(client, another_user: AuthenticatedUser, another_household: HouseholdResponse):

    response = await client.post(
        f"/households/{another_household.household_id}/meals",
        headers = another_user.headers,
        json = {
            "meal_date": day(1),
            "local_date": day(),
            "meal_type": "DINNER",
            "description": "Vegetable rice"
        }
    )

    assert response.status_code == 201

    return response.json()

@pytest.fixture
async def created_food_allocation(
    client,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    created_meal,
    created_food_storage
):

    path = f"/households/{created_household.household_id}/meals/{created_meal['meal_id']}/allocations"

    response = await client.patch(
        path,
        headers = authenticated_user.headers,
        json = {"allocations": [{
            "storage_id": created_food_storage["storage_id"],
            "allocated_quantity": "200.00"
        }]}
    )

    assert response.status_code == 200, response.text

    allocations = await client.get(path, headers = authenticated_user.headers)

    return allocations.json()[0]

# Update

@pytest.fixture
async def created_meal_attendance(
    client,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    created_meal
):

    response = await client.put(
        f"/households/{created_household.household_id}"
        f"/meals/{created_meal['meal_id']}/attendance/me",
        headers = authenticated_user.headers,
        json = { "attendance_status": "ATTENDING" }
    )

    assert response.status_code == 200

    return response.json()
