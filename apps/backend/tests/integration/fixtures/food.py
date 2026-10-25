import pytest

# Create

@pytest.fixture
async def created_food_item(client, authenticated_user, created_household):

    data = {
        "name": "Household rice",
        "category": "Grains",
        "default_unit": "g"
    }

    response = await client.post(
        f"/households/{created_household['household_id']}/food/items",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" },
        json = data
    )

    assert response.status_code == 201, response.text

    return response.json()

@pytest.fixture
def storage_data(created_food_item):

    return {
        "fooditem_id": created_food_item["fooditem_id"],
        "current_quantity": "500.25",
        "unit": "g",
        "is_opened": True,
        "food_state": "RAW",
        "is_leftover": False,
        "storage_location": "Fridge"
    }

@pytest.fixture
async def created_food_storage(
    client,
    authenticated_user,
    created_household,
    storage_data
):

    response = await client.post(
        f"/households/{created_household['household_id']}/food/storage",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" },
        json = storage_data
    )

    assert response.status_code == 201, response.text

    return response.json()

@pytest.fixture
async def another_household_food_item(
    client,
    another_user,
    another_household
):

    household_id = another_household["household_id"]

    data = {
        "name": "Other household rice",
        "category": "Grains",
        "default_unit": "g"
    }

    response = await client.post(
        f"/households/{household_id}/food/items",
        headers = { "Authorization": f"Bearer {another_user['token']}" },
        json = data
    )

    assert response.status_code == 201, response.text

    return response.json()
