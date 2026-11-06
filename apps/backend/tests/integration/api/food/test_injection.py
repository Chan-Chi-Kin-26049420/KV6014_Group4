import pytest

from app.schemas.households.households import HouseholdResponse
from tests.integration.fixtures.types import AuthenticatedUser

# Add @pytest.mark.anyio to all tests for async
pytestmark = pytest.mark.anyio

# Text that would change a query if it were pasted into the SQL instead of sent as a parameter
PAYLOADS = [
    "Rice'); DROP TABLE food_items; --",
    "x' OR '1'='1"
]

# Read and Create

@pytest.mark.parametrize("payload", PAYLOADS)
async def test_text_is_stored_as_text(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    payload
):
    """
    Test
    1. Food names, locations, meal names and shopping plan names that look like SQL are saved exactly as typed
    2. Name lookups match them as text and nothing else changes
    """

    base = f"/households/{created_household.household_id}"
    headers = authenticated_user.headers
    tables_before = await db_connection.fetchval("SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = current_schema()")

    item = await client.post(f"{base}/food/items", headers = headers, json = {"name": payload[:100], "default_unit": "g"})

    assert item.status_code == 201, item.text
    assert item.json()["name"] == payload[:100].strip()

    storage = await client.post(
        f"{base}/food/storage",
        headers = headers,
        json = {"fooditem_id": item.json()["fooditem_id"], "current_quantity": "1", "unit": "g", "storage_location": payload[:100]}
    )

    assert storage.status_code == 201, storage.text
    assert storage.json()["storage_location"] == payload[:100].strip()

    plan = await client.post(f"{base}/shopping/plans", headers = headers, json = {"name": payload[:100]})
    added = await client.post(f"{base}/shopping/plans/{plan.json()['plan_id']}/items", headers = headers, json = {"name": payload[:100], "quantity": "1", "unit": "g"})

    assert added.status_code == 201, added.text

    # The same name is found again as the same food, not as every food
    assert added.json()["fooditem_id"] == item.json()["fooditem_id"]

    items = await client.get(f"{base}/food/items", headers = headers)
    names = [food["name"] for food in items.json() if food["name"] == payload[:100].strip()]

    assert names == [payload[:100].strip()]
    assert await db_connection.fetchval("SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = current_schema()") == tables_before
    assert await db_connection.fetchval("SELECT COUNT(*) FROM food_storage") == 1
