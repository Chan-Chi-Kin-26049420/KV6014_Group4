from decimal import Decimal
from uuid import UUID

import pytest

from app.schemas.households.households import HouseholdResponse
from tests.integration.fixtures.types import AuthenticatedUser

# Add @pytest.mark.anyio to all tests for async
pytestmark = pytest.mark.anyio

async def add_storage(client, user: AuthenticatedUser, household_id, name: str, quantity: str, unit: str = "g") -> dict:

    base = f"/households/{household_id}/food"
    item = await client.post(f"{base}/items", headers = user.headers, json = {"name": name, "default_unit": unit})
    response = await client.post(
        f"{base}/storage",
        headers = user.headers,
        json = {"fooditem_id": item.json()["fooditem_id"], "current_quantity": quantity, "unit": unit}
    )

    assert response.status_code == 201, response.text

    return response.json()

async def history(client, user: AuthenticatedUser, household_id, storage_id) -> list[dict]:

    response = await client.get(f"/households/{household_id}/food/storage/{storage_id}/history", headers = user.headers)

    assert response.status_code == 200, response.text

    return response.json()

# Create: converted food

async def test_make_food_from_food_at_home(
    client,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse
):
    """
    Test
    1. A new food is made from food at home: each food used goes down by the amount used
    2. Food with nothing left is closed as used up
    3. The new food is marked converted, cooked by default, and linked both ways
    4. The history says the food was converted and who did it
    """

    household_id = created_household.household_id
    chicken = await add_storage(client, authenticated_user, household_id, "Chicken", "500")
    rice = await add_storage(client, authenticated_user, household_id, "Rice", "300")

    response = await client.post(
        f"/households/{household_id}/food/conversions",
        headers = authenticated_user.headers,
        json = {
            "sources": [{"storage_id": chicken["storage_id"], "quantity": "200"}, {"storage_id": rice["storage_id"], "quantity": "300"}],
            "name": "Chicken curry",
            "quantity": "4",
            "unit": "portion",
            "is_leftover": True,
            "storage_location": "Fridge"
        }
    )

    assert response.status_code == 201, response.text

    made = response.json()
    curry_id = made["storage"]["storage_id"]

    assert made["storage"]["is_converted"] is True
    assert made["storage"]["food_state"] == "COOKED"
    assert made["storage"]["is_leftover"] is True
    assert [(link["name"], Decimal(link["quantity"]), link["unit"]) for link in made["made_from"]] == [("Chicken", Decimal("200"), "g"), ("Rice", Decimal("300"), "g")]

    base = f"/households/{household_id}/food/storage"
    chicken_now = (await client.get(f"{base}/{chicken['storage_id']}", headers = authenticated_user.headers)).json()
    rice_now = (await client.get(f"{base}/{rice['storage_id']}", headers = authenticated_user.headers)).json()

    assert Decimal(chicken_now["current_quantity"]) == Decimal("300")
    assert chicken_now["status"] == "AVAILABLE"
    assert Decimal(rice_now["current_quantity"]) == Decimal("0")
    assert rice_now["status"] == "CONSUMED"

    links = (await client.get(f"{base}/{chicken['storage_id']}/conversions", headers = authenticated_user.headers)).json()

    assert links["made_from"] == []
    assert [link["storage_id"] for link in links["used_for"]] == [curry_id]
    assert links["used_for"][0]["name"] == "Chicken curry"

    links = (await client.get(f"{base}/{curry_id}/conversions", headers = authenticated_user.headers)).json()

    assert {link["name"] for link in links["made_from"]} == {"Chicken", "Rice"}

    events = await history(client, authenticated_user, household_id, rice["storage_id"])

    converted = {event["change_type"]: event["change_value"] for event in events if event["event_type"] == "CONVERTED"}

    assert converted == {"CURRENT_QUANTITY": "-300", "STATUS": "CONSUMED"}
    assert {event["user_name"] for event in events} == {"Noel"}

# Update: freezing

async def test_freeze_and_thaw_food(
    client,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    created_food_storage
):
    """
    Test
    1. Freezing records when the food went into the freezer, and keeps that day when saved again
    2. Thawing clears it
    3. Both are in the history
    """

    url = f"/households/{created_household.household_id}/food/storage/{created_food_storage['storage_id']}"

    response = await client.patch(url, headers = authenticated_user.headers, json = {"is_frozen": True, "storage_location": "Freezer"})

    assert response.status_code == 200, response.text

    frozen_at = response.json()["frozen_at"]

    assert frozen_at is not None
    assert response.json()["storage_location"] == "Freezer"

    response = await client.patch(url, headers = authenticated_user.headers, json = {"is_frozen": True, "is_opened": False})

    assert response.json()["frozen_at"] == frozen_at

    response = await client.patch(url, headers = authenticated_user.headers, json = {"is_frozen": False, "storage_location": "Fridge"})

    assert response.json()["frozen_at"] is None

    events = await history(client, authenticated_user, created_household.household_id, created_food_storage["storage_id"])
    frozen = [event["change_value"] for event in events if event["change_type"] == "IS_FROZEN"]

    assert frozen == ["false", "true"]

    response = await client.patch(url, headers = authenticated_user.headers, json = {"is_frozen": None})

    assert response.status_code == 422

# Read: food to buy again

async def test_used_up_food_to_buy_again(
    client,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse
):
    """
    Test
    1. Food used up recently is suggested with the amount it started with
    2. Food the household still has some of is not suggested
    3. Discarded food is not suggested
    """

    household_id = created_household.household_id
    base = f"/households/{household_id}/food/storage"
    milk = await add_storage(client, authenticated_user, household_id, "Milk", "1000", "ml")
    eggs = await add_storage(client, authenticated_user, household_id, "Eggs", "6", "piece")
    await add_storage(client, authenticated_user, household_id, "Eggs", "12", "piece")
    bread = await add_storage(client, authenticated_user, household_id, "Bread", "1", "loaf")

    await client.post(f"{base}/{milk['storage_id']}/consume", headers = authenticated_user.headers, json = {"quantity": "1000"})
    await client.post(f"{base}/{eggs['storage_id']}/consume", headers = authenticated_user.headers, json = {"quantity": "6"})
    await client.post(f"{base}/{bread['storage_id']}/discard", headers = authenticated_user.headers, json = {"quantity": "1"})

    response = await client.get(f"/households/{household_id}/food/used-up", headers = authenticated_user.headers)

    assert response.status_code == 200, response.text
    assert [(food["name"], Decimal(food["last_quantity"]), food["unit"]) for food in response.json()] == [("Milk", Decimal("1000"), "ml")]

async def test_used_up_food_adds_up_batches(
    client,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse
):
    """
    Test
    1. Consumed batches of the same food and unit are added together
    """

    household_id = created_household.household_id
    base = f"/households/{household_id}/food/storage"
    first = await add_storage(client, authenticated_user, household_id, "Milk", "1000", "ml")
    second = await add_storage(client, authenticated_user, household_id, "Milk", "500", "ml")

    await client.post(f"{base}/{first['storage_id']}/consume", headers = authenticated_user.headers, json = {"quantity": "1000"})
    await client.post(f"{base}/{second['storage_id']}/consume", headers = authenticated_user.headers, json = {"quantity": "500"})

    response = await client.get(f"/households/{household_id}/food/used-up", headers = authenticated_user.headers)

    assert response.status_code == 200, response.text
    assert [(food["name"], Decimal(food["last_quantity"]), food["unit"]) for food in response.json()] == [("Milk", Decimal("1500"), "ml")]

# Delete: undoing a conversion

async def make_curry(client, user, household_id) -> tuple[dict, dict, dict]:

    chicken = await add_storage(client, user, household_id, "Chicken", "500")
    rice = await add_storage(client, user, household_id, "Rice", "300")
    response = await client.post(
        f"/households/{household_id}/food/conversions",
        headers = user.headers,
        json = {
            "sources": [{"storage_id": chicken["storage_id"], "quantity": "200"}, {"storage_id": rice["storage_id"], "quantity": "300"}],
            "name": "Chicken curry",
            "quantity": "4",
            "unit": "portion"
        }
    )

    assert response.status_code == 201, response.text

    return chicken, rice, response.json()["storage"]

async def test_undo_making_food(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse
):
    """
    Test
    1. Made food can be undone straight after: it is removed and the food used goes back
    2. Food that was used up is reopened, and its history says the amount and the status came back
    """

    household_id = created_household.household_id
    chicken, rice, curry = await make_curry(client, authenticated_user, household_id)
    base = f"/households/{household_id}/food"

    links = (await client.get(f"{base}/storage/{curry['storage_id']}/conversions", headers = authenticated_user.headers)).json()

    assert links["can_undo"] is True

    response = await client.delete(f"{base}/storage/{curry['storage_id']}/conversions", headers = authenticated_user.headers)

    assert response.status_code == 200, response.text
    assert {(link["name"], Decimal(link["quantity"])) for link in response.json()["restored"]} == {("Chicken", Decimal("200")), ("Rice", Decimal("300"))}

    stock = {record["storage_id"]: record for record in await db_connection.fetch("SELECT storage_id, current_quantity, status FROM food_storage")}

    assert curry["storage_id"] not in {str(storage_id) for storage_id in stock}
    assert (stock[UUID(chicken["storage_id"])]["current_quantity"], stock[UUID(chicken["storage_id"])]["status"]) == (Decimal("500"), "AVAILABLE")
    assert (stock[UUID(rice["storage_id"])]["current_quantity"], stock[UUID(rice["storage_id"])]["status"]) == (Decimal("300"), "AVAILABLE")
    assert await db_connection.fetchval("SELECT COUNT(*) FROM food_conversions") == 0

    events = await history(client, authenticated_user, household_id, rice["storage_id"])

    changes = {(event["event_type"], event["change_type"], event["change_value"]) for event in events}

    assert ("CONVERTED", "UNDONE", "300.00") in changes
    assert ("CONVERTED", "STATUS", "AVAILABLE") in changes

    chicken_events = await history(client, authenticated_user, household_id, chicken["storage_id"])

    assert ("CONVERTED", "STATUS", "AVAILABLE") not in {(event["event_type"], event["change_type"], event["change_value"]) for event in chicken_events}
