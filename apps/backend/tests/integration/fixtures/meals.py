import pytest

# Create

@pytest.fixture
async def created_recipe(client, authenticated_user, created_household):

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

    return response.json()

@pytest.fixture
async def another_household_recipe(client, another_user, another_household):

    response = await client.post(
        f"/households/{another_household['household_id']}/recipes",
        headers = { "Authorization": f"Bearer {another_user['token']}" },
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
async def created_meal(client, authenticated_user, created_household):

    response = await client.post(
        f"/households/{created_household['household_id']}/meals",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" },
        json = {
            "meal_date": "2026-10-21",
            "meal_type": "DINNER",
            "description": "Chicken rice"
        }
    )

    assert response.status_code == 201

    return response.json()

@pytest.fixture
async def another_household_meal(client, another_user, another_household):

    response = await client.post(
        f"/households/{another_household['household_id']}/meals",
        headers = { "Authorization": f"Bearer {another_user['token']}" },
        json = {
            "meal_date": "2026-10-21",
            "meal_type": "DINNER",
            "description": "Vegetable rice"
        }
    )

    assert response.status_code == 201

    return response.json()

@pytest.fixture
async def created_food_allocation(
    client,
    authenticated_user,
    created_household,
    created_meal,
    created_food_storage
):

    response = await client.post(
        f"/households/{created_household['household_id']}"
        f"/meals/{created_meal['meal_id']}/allocations",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" },
        json = {
            "storage_id": created_food_storage["storage_id"],
            "allocated_quantity": "200.00"
        }
    )

    assert response.status_code == 201

    return response.json()

# Update

@pytest.fixture
async def created_meal_attendance(
    client,
    authenticated_user,
    created_household,
    created_meal
):

    response = await client.put(
        f"/households/{created_household['household_id']}"
        f"/meals/{created_meal['meal_id']}/attendance/me",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" },
        json = { "attendance_status": "ATTENDING" }
    )

    assert response.status_code == 200

    return response.json()
