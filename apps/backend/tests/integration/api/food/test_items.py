from uuid import UUID

import pytest

from app.repositories.food import items as food_items
from app.schemas.households.households import HouseholdResponse
from tests.integration.fixtures.types import AuthenticatedUser

# Add @pytest.mark.anyio to all tests for async
pytestmark = pytest.mark.anyio

# Create

async def test_create_food_item(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse
):
    """
    Test
    1. Creating a food item saves its information
    2. The food item belongs to the household specified
    """

    household_id = created_household.household_id

    data = {
        "name": "Custom rice",
        "category": "Grains",
        "default_unit": "g"
    }

    response = await client.post(
        f"/households/{created_household.household_id}/food/items",
        headers = authenticated_user.headers,
        json = data
    )

    assert response.status_code == 201, response.text

    fooditem_id = UUID(response.json()["fooditem_id"])

    # Read the saved food item through the real repository

    record = await food_items.get_food_item_by_id(
        db_connection,
        fooditem_id
    )

    # Test if record is same as inserted
    assert record is not None
    assert record["scope_household_id"] == household_id
    assert record["name"] == data["name"]
    assert record["category"] == data["category"]
    assert record["default_unit"] == data["default_unit"]

async def test_create_food_item_reuses_same_name(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse
):
    """
    Test
    1. Creating a food item again with a different case returns the existing item
    2. Only one item with that name exists in the household
    """

    path = f"/households/{created_household.household_id}/food/items"

    first = await client.post(path, headers = authenticated_user.headers, json = {"name": "Custom rice", "category": "Grains", "default_unit": "g"})
    second = await client.post(path, headers = authenticated_user.headers, json = {"name": " CUSTOM rice ", "category": None, "default_unit": "kg"})

    assert first.status_code == 201, first.text
    assert second.status_code == 201, second.text
    assert second.json() == first.json()

    count = await db_connection.fetchval(
        "SELECT count(*) FROM food_items WHERE scope_household_id = $1 AND lower(name) = 'custom rice'",
        created_household.household_id
    )

    assert count == 1

async def test_create_food_item_reuses_common_item(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse
):
    """
    Test
    1. A name matching a common food item returns the common item
    2. No household copy of the common item is created
    """

    response = await client.post(
        f"/households/{created_household.household_id}/food/items",
        headers = authenticated_user.headers,
        json = {"name": "milk", "category": "Dairy", "default_unit": "ml"}
    )

    assert response.status_code == 201, response.text
    assert response.json()["scope_household_id"] is None
    assert response.json()["name"] == "Milk"

    count = await db_connection.fetchval(
        "SELECT count(*) FROM food_items WHERE scope_household_id = $1",
        created_household.household_id
    )

    assert count == 0

@pytest.mark.parametrize("membership_status", [None, "INACTIVE"])
async def test_create_food_item_without_active_membership(
    client,
    db_connection,
    created_household: HouseholdResponse,
    another_user: AuthenticatedUser,
    membership_status
):
    """
    Test
    1. Non-members and inactive members cannot create household food items
    2. Rejected requests do not add visible food items
    """

    household_id = created_household.household_id

    # For non-members, do not create a membership
    if membership_status is not None:

        await db_connection.execute(
            """
            INSERT INTO household_memberships (household_id, user_id, role, status)
            VALUES ($1, $2, 'MEMBER', $3)
            """,
            household_id,
            another_user.user_id,
            membership_status
        )

    items_before = await food_items.get_visible_food_items_by_household_id(
        db_connection,
        household_id
    )

    response = await client.post(
        f"/households/{household_id}/food/items",
        headers = another_user.headers,
        json = {
            "name": "Unauthorized food",
            "category": None,
            "default_unit": "g"
        }
    )

    assert response.status_code == 403, response.text
    assert response.json()["detail"] == "Active household membership required"

    items_after = await food_items.get_visible_food_items_by_household_id(
        db_connection,
        household_id
    )

    item_ids_before = {
        record["fooditem_id"]
        for record in items_before
    }

    item_ids_after = {
        record["fooditem_id"]
        for record in items_after
    }

    assert item_ids_after == item_ids_before

# Read

async def test_food_items_exclude_other_households(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    created_food_item,
    another_household_food_item
):
    """
    Test
    1. Common food items are visible to the household
    2. The household's own custom food items are visible
    3. Another household's private food items are not visible
    """

    # Create a shared item without depending on specific seed names or IDs

    common_food_item = await food_items.create_food_item(
        db_connection,
        scope_household_id = None,
        name = "Shared test grain",
        category = "Grains",
        default_unit = "g"
    )

    response = await client.get(
        f"/households/{created_household.household_id}/food/items",
        headers = authenticated_user.headers
    )

    assert response.status_code == 200, response.text

    items = {
        item["fooditem_id"]: item
        for item in response.json()
    }

    common_fooditem_id = str(common_food_item["fooditem_id"])

    assert common_fooditem_id in items
    assert items[common_fooditem_id]["scope_household_id"] is None
    assert created_food_item["fooditem_id"] in items
    assert another_household_food_item["fooditem_id"] not in items
