from decimal import Decimal
from uuid import UUID

import pytest

from tests.dates import day

# Add @pytest.mark.anyio to all tests for async
pytestmark = pytest.mark.anyio

async def review_and_confirm(client, headers, base, changes) -> dict:

    review = await client.post(f"{base}/updates/review", headers = headers, json = {"changes": changes, "local_date": day()})

    assert review.status_code == 200, review.text
    assert review.json()["questions"] == [], review.json()["questions"]

    confirm = await client.post(
        f"{base}/updates/confirm",
        headers = headers,
        json = {"changes": review.json()["changes"], "snapshots": review.json()["snapshots"], "local_date": day()}
    )

    assert confirm.status_code == 200, confirm.text

    return review.json()

# Update

async def test_written_update_changes_a_meal_with_food(
    client,
    db_connection,
    authenticated_user,
    created_household,
    created_food_storage,
    created_meal,
    created_meal_attendance
):
    """
    Test
    1. One update can use food and rename and move a meal, saved together
    2. Moving the meal asks members again who is eating, and the changes are recorded
    """

    base = f"/households/{created_household.household_id}"
    meal_id = created_meal["meal_id"]

    await review_and_confirm(client, authenticated_user.headers, base, [
        {"action": "consume_food", "storage_id": created_food_storage["storage_id"], "quantity": "100"},
        {"action": "update_meal", "meal_id": meal_id, "description": "Fried rice", "meal_date": day(2), "remarks": "Use the old rice"}
    ])

    meal = await db_connection.fetchrow("SELECT * FROM meals WHERE meal_id = $1", UUID(meal_id))

    assert (meal["description"], meal["meal_date"].isoformat(), meal["meal_type"], meal["remarks"]) == ("Fried rice", day(2), "DINNER", "Use the old rice")
    assert await db_connection.fetchval("SELECT current_quantity FROM food_storage") == Decimal("400.25")
    assert await db_connection.fetchval("SELECT COUNT(*) FROM meal_attendance WHERE meal_id = $1", UUID(meal_id)) == 0
    assert {record["change_type"] for record in await db_connection.fetch("SELECT change_type FROM meal_changes")} == {"CREATED", "ATTENDANCE_CHANGED", "RENAMED", "RESCHEDULED", "REMARKS_CHANGED"}

@pytest.mark.parametrize("quantity, allocated", [("300", "300"), ("0", "0")])
async def test_written_update_sets_reserved_food(
    client,
    db_connection,
    authenticated_user,
    created_household,
    created_meal,
    created_food_allocation,
    quantity,
    allocated
):
    """
    Test
    1. A written update sets the total a meal keeps of a food: more, less, or 0 to free it
    """

    base = f"/households/{created_household.household_id}"

    await review_and_confirm(client, authenticated_user.headers, base, [
        {"action": "reserve_food", "meal_id": created_meal["meal_id"], "storage_id": created_food_allocation["storage_id"], "quantity": quantity}
    ])

    assert await db_connection.fetchval("SELECT allocated_quantity FROM food_storage") == Decimal(allocated)
    change = await db_connection.fetchrow("SELECT change_type, details FROM meal_changes ORDER BY created_at DESC LIMIT 1")
    assert change["change_type"] == ("FOOD_RELEASED" if quantity == "0" else "FOOD_CHANGED")
