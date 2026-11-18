from decimal import Decimal
from uuid import UUID

import pytest

from app.schemas.households.households import HouseholdResponse
from tests.integration.fixtures.types import AuthenticatedUser
from tests.dates import day
from uuid import uuid4

# Add @pytest.mark.anyio to all tests for async
pytestmark = pytest.mark.anyio

async def meal_changes(client, user: AuthenticatedUser, household_id, meal_id) -> list[dict]:

    response = await client.get(f"/households/{household_id}/meals/{meal_id}/changes", headers = user.headers)

    assert response.status_code == 200, response.text

    return response.json()

async def allocated_quantity(db_connection, storage_id) -> Decimal:

    return await db_connection.fetchval("SELECT allocated_quantity FROM food_storage WHERE storage_id = $1", UUID(storage_id))

# Update

async def test_reschedule_and_rename_meal(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    created_meal,
    created_food_allocation,
    created_meal_attendance
):
    """
    Test
    1. A meal still to come can be moved to another day and meal and renamed
    2. Its reserved food stays with it
    3. Members are asked again who is eating, since the answers were for the old day
    4. Each change is recorded with who made it, newest first
    """

    base = f"/households/{created_household.household_id}/meals/{created_meal['meal_id']}"

    response = await client.patch(
        base,
        headers = authenticated_user.headers,
        json = {"local_date": day(), "meal_date": day(2), "meal_type": "LUNCH", "description": "Beef noodles"}
    )

    assert response.status_code == 200, response.text
    assert response.json()["meal_date"] == day(2)
    assert response.json()["meal_type"] == "LUNCH"
    assert response.json()["description"] == "Beef noodles"

    assert await db_connection.fetchval("SELECT status FROM food_allocations WHERE allocation_id = $1", UUID(created_food_allocation["allocation_id"])) == "ACTIVE"
    assert await db_connection.fetchval("SELECT COUNT(*) FROM meal_attendance WHERE meal_id = $1", UUID(created_meal["meal_id"])) == 0

    changes = await meal_changes(client, authenticated_user, created_household.household_id, created_meal["meal_id"])

    assert [change["change_type"] for change in changes] == ["RENAMED", "RESCHEDULED", "ATTENDANCE_CHANGED", "FOOD_RESERVED", "CREATED"]
    assert changes[0]["details"] == {"from": "Chicken rice", "to": "Beef noodles"}
    assert changes[1]["details"] == {"from_date": day(1), "from_type": "DINNER", "to_date": day(2), "to_type": "LUNCH"}
    assert changes[2]["details"] == {"attendance_status": "ATTENDING"}
    assert changes[3]["details"]["storage_id"] == created_food_allocation["storage_id"]
    assert Decimal(changes[3]["details"]["quantity"]) == Decimal("200")
    assert {change["user_id"] for change in changes} == {str(authenticated_user.user_id)}
    assert changes[0]["user_name"]

# Update

async def test_cancel_meal_frees_food_and_declines_wishes(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    created_meal,
    created_food_storage,
    created_food_allocation
):
    """
    Test
    1. Cancelling frees all the meal's reserved food
    2. The freed food shows how much is free before and after, and which other meals still use it
    3. Open wishes for the meal are declined
    4. The cancellation is recorded
    """

    household_id = created_household.household_id
    storage_id = created_food_storage["storage_id"]

    other = await client.post(
        f"/households/{household_id}/meals",
        headers = authenticated_user.headers,
        json = {"meal_date": day(3), "local_date": day(), "meal_type": "LUNCH", "description": "Fried rice"}
    )
    other_id = other.json()["meal_id"]

    assert (await client.patch(
        f"/households/{household_id}/meals/{other_id}/allocations",
        headers = authenticated_user.headers,
        json = {"allocations": [{"storage_id": storage_id, "allocated_quantity": "100"}]}
    )).status_code == 200

    wish = await client.post(
        f"/households/{household_id}/meals/{created_meal['meal_id']}/suggestions",
        headers = authenticated_user.headers,
        json = {"local_date": day(), "description": "Something spicy"}
    )

    assert wish.status_code == 201, wish.text

    response = await client.post(f"/households/{household_id}/meals/{created_meal['meal_id']}/cancel", headers = authenticated_user.headers)

    assert response.status_code == 200, response.text

    body = response.json()

    assert body["meal"]["status"] == "CANCELLED"
    assert len(body["released"]) == 1

    released = body["released"][0]

    assert released["storage_id"] == storage_id
    assert Decimal(released["freed"]) == Decimal("200")
    assert Decimal(released["free_before"]) == Decimal("200.25")
    assert Decimal(released["free_after"]) == Decimal("400.25")
    assert [meal["meal_id"] for meal in released["other_meals"]] == [other_id]
    assert released["other_meals"][0]["description"] == "Fried rice"

    assert await allocated_quantity(db_connection, storage_id) == Decimal("100")
    assert await db_connection.fetchval("SELECT status FROM food_allocations WHERE allocation_id = $1", UUID(created_food_allocation["allocation_id"])) == "RELEASED"
    assert await db_connection.fetchval("SELECT status FROM meal_suggestions WHERE suggestion_id = $1", UUID(wish.json()["suggestion_id"])) == "DECLINED"

    changes = await meal_changes(client, authenticated_user, household_id, created_meal["meal_id"])

    assert changes[0]["change_type"] == "CANCELLED"
    assert changes[0]["details"] == {"freed_count": 1}

# Update

async def test_set_reserved_amounts(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    created_meal,
    created_food_item,
    created_food_storage,
    created_food_allocation
):
    """
    Test
    1. Several foods are set at once: one reserved less, one newly reserved
    2. Each changed food comes back with how much is free before and after
    3. Each change is recorded
    """

    household_id = created_household.household_id
    second = await client.post(
        f"/households/{household_id}/food/storage",
        headers = authenticated_user.headers,
        json = {"fooditem_id": created_food_item["fooditem_id"], "current_quantity": "100", "unit": "g"}
    )

    assert second.status_code == 201, second.text

    response = await client.patch(
        f"/households/{household_id}/meals/{created_meal['meal_id']}/allocations",
        headers = authenticated_user.headers,
        json = {"allocations": [
            {"storage_id": created_food_storage["storage_id"], "allocated_quantity": "50"},
            {"storage_id": second.json()["storage_id"], "allocated_quantity": "40"}
        ]}
    )

    assert response.status_code == 200, response.text

    foods = {food["storage_id"]: food for food in response.json()}
    first = foods[created_food_storage["storage_id"]]

    assert Decimal(first["freed"]) == Decimal("150")
    assert Decimal(first["free_before"]) == Decimal("300.25")
    assert Decimal(first["free_after"]) == Decimal("450.25")
    assert first["other_meals"] == []
    assert Decimal(foods[second.json()["storage_id"]]["freed"]) == Decimal("-40")
    assert await allocated_quantity(db_connection, created_food_storage["storage_id"]) == Decimal("50")
    assert await allocated_quantity(db_connection, second.json()["storage_id"]) == Decimal("40")

    changes = await meal_changes(client, authenticated_user, household_id, created_meal["meal_id"])

    assert sorted(change["change_type"] for change in changes[:2]) == ["FOOD_CHANGED", "FOOD_RESERVED"]

async def test_set_reserved_amount_to_zero_removes_it(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    created_meal,
    created_food_storage,
    created_food_allocation
):
    """
    Test
    1. Zero removes the reservation and frees all of it
    2. Unchanged amounts change nothing
    """

    base = f"/households/{created_household.household_id}/meals/{created_meal['meal_id']}/allocations"
    storage_id = created_food_storage["storage_id"]

    response = await client.patch(base, headers = authenticated_user.headers, json = {"allocations": [{"storage_id": storage_id, "allocated_quantity": "200"}]})

    assert response.status_code == 200, response.text
    assert response.json() == []

    response = await client.patch(base, headers = authenticated_user.headers, json = {"allocations": [{"storage_id": storage_id, "allocated_quantity": "0"}]})

    assert response.status_code == 200, response.text
    assert Decimal(response.json()[0]["freed"]) == Decimal("200")
    assert Decimal(response.json()[0]["free_after"]) == Decimal("500.25")
    assert await allocated_quantity(db_connection, storage_id) == Decimal("0")
    assert await db_connection.fetchval("SELECT status FROM food_allocations WHERE allocation_id = $1", UUID(created_food_allocation["allocation_id"])) == "RELEASED"

    changes = await meal_changes(client, authenticated_user, created_household.household_id, created_meal["meal_id"])

    assert changes[0]["change_type"] == "FOOD_RELEASED"
    assert Decimal(changes[0]["details"]["quantity"]) == Decimal("200")

# Edge cases

async def test_update_meal_remarks_only_keeps_attendance(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    created_meal,
    created_meal_attendance
):
    """
    Test
    1. Only the fields given change
    2. Same day and meal keeps who is eating
    3. Clearing the remarks is recorded
    """

    base = f"/households/{created_household.household_id}/meals/{created_meal['meal_id']}"

    response = await client.patch(base, headers = authenticated_user.headers, json = {"local_date": day(), "remarks": "Cook at 6 pm"})

    assert response.status_code == 200, response.text
    assert response.json()["description"] == "Chicken rice"
    assert response.json()["remarks"] == "Cook at 6 pm"

    response = await client.patch(base, headers = authenticated_user.headers, json = {"local_date": day(), "remarks": None})

    assert response.status_code == 200, response.text
    assert response.json()["remarks"] is None
    assert await db_connection.fetchval("SELECT COUNT(*) FROM meal_attendance WHERE meal_id = $1", UUID(created_meal["meal_id"])) == 1

    changes = await meal_changes(client, authenticated_user, created_household.household_id, created_meal["meal_id"])

    assert [(change["change_type"], change["details"]) for change in changes[:2]] == [("REMARKS_CHANGED", {"removed": True}), ("REMARKS_CHANGED", {"removed": False})]

async def test_empty_remarks_are_not_reported_removed(
    client,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse
):
    """
    Test
    1. A meal planned with empty remarks has no remarks
    2. Renaming it later does not also say its remarks were removed
    """

    base = f"/households/{created_household.household_id}/meals"

    created = await client.post(base, headers = authenticated_user.headers, json = {
        "meal_date": day(1), "local_date": day(), "meal_type": "LUNCH", "description": "Soup", "remarks": ""
    })

    assert created.status_code == 201, created.text
    assert created.json()["remarks"] is None

    meal_id = created.json()["meal_id"]
    response = await client.patch(f"{base}/{meal_id}", headers = authenticated_user.headers, json = {"local_date": day(), "description": "Tomato soup"})

    assert response.status_code == 200, response.text

    changes = await meal_changes(client, authenticated_user, created_household.household_id, meal_id)

    assert [change["change_type"] for change in changes] == ["RENAMED", "CREATED"]

@pytest.mark.parametrize(("body", "status_code"), [
    ({}, 422),
    ({"description": None}, 422),
    ({"meal_date": None}, 422),
    ({"meal_date": day(-1)}, 422),
    ({"description": ""}, 422),
    ({"status": "COMPLETED"}, 422)
])
async def test_update_meal_rejects_invalid_changes(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    created_meal,
    body,
    status_code
):
    """
    Test
    1. A change is needed, names, dates and meal types cannot be cleared, and past dates are rejected
    2. The status cannot be changed this way
    3. Nothing is saved or recorded
    """

    response = await client.patch(
        f"/households/{created_household.household_id}/meals/{created_meal['meal_id']}",
        headers = authenticated_user.headers,
        json = {"local_date": day(), **body}
    )

    assert response.status_code == status_code, response.text

    record = await db_connection.fetchrow("SELECT * FROM meals WHERE meal_id = $1", UUID(created_meal["meal_id"]))

    assert record["description"] == "Chicken rice"
    assert record["meal_date"].isoformat() == day(1)
    assert await db_connection.fetchval("SELECT COUNT(*) FROM meal_changes WHERE change_type <> 'CREATED'") == 0

async def test_finished_or_cancelled_meal_cannot_change(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    created_meal
):
    """
    Test
    1. A cancelled meal cannot be edited, cancelled again or have food changed
    """

    base = f"/households/{created_household.household_id}/meals/{created_meal['meal_id']}"

    assert (await client.post(f"{base}/cancel", headers = authenticated_user.headers)).status_code == 200

    response = await client.patch(base, headers = authenticated_user.headers, json = {"local_date": day(), "description": "Soup"})

    assert response.status_code == 409
    assert response.json()["detail"] == "Only meals still to come can be changed"

    response = await client.post(f"{base}/cancel", headers = authenticated_user.headers)

    assert response.status_code == 409
    assert response.json()["detail"] == "Only a planned meal can be cancelled"

async def test_cancel_meal_without_food(
    client,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    created_meal
):
    """
    Test
    1. A meal with nothing reserved is cancelled with nothing freed
    """

    response = await client.post(f"/households/{created_household.household_id}/meals/{created_meal['meal_id']}/cancel", headers = authenticated_user.headers)

    assert response.status_code == 200, response.text
    assert response.json()["released"] == []

async def test_reserving_the_same_food_again_combines(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    created_meal,
    created_food_storage,
    created_food_allocation
):
    """
    Test
    1. Reserving more of a food the meal already has keeps the same reservation
    2. It is recorded as a change from the old amount to the new one
    """

    path = f"/households/{created_household.household_id}/meals/{created_meal['meal_id']}/allocations"
    response = await client.patch(
        path,
        headers = authenticated_user.headers,
        json = {"allocations": [{"storage_id": created_food_storage["storage_id"], "allocated_quantity": "250"}]}
    )

    assert response.status_code == 200, response.text
    allocations = (await client.get(path, headers = authenticated_user.headers)).json()
    assert [allocation["allocation_id"] for allocation in allocations] == [created_food_allocation["allocation_id"]]
    assert Decimal(allocations[0]["allocated_quantity"]) == Decimal("250")
    assert await db_connection.fetchval("SELECT COUNT(*) FROM food_allocations WHERE meal_id = $1 AND status = 'ACTIVE'", UUID(created_meal["meal_id"])) == 1
    assert await allocated_quantity(db_connection, created_food_storage["storage_id"]) == Decimal("250")

    changes = await meal_changes(client, authenticated_user, created_household.household_id, created_meal["meal_id"])

    assert changes[0]["change_type"] == "FOOD_CHANGED"
    assert (Decimal(changes[0]["details"]["from"]), Decimal(changes[0]["details"]["to"])) == (Decimal("200"), Decimal("250"))

async def test_set_reserved_amounts_is_all_or_nothing(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    created_meal,
    created_food_item,
    created_food_storage,
    created_food_allocation
):
    """
    Test
    1. Asking for more than is free of one food rejects the whole list
    2. Nothing else in the list is saved
    """

    second = await client.post(
        f"/households/{created_household.household_id}/food/storage",
        headers = authenticated_user.headers,
        json = {"fooditem_id": created_food_item["fooditem_id"], "current_quantity": "100", "unit": "g"}
    )

    response = await client.patch(
        f"/households/{created_household.household_id}/meals/{created_meal['meal_id']}/allocations",
        headers = authenticated_user.headers,
        json = {"allocations": [
            {"storage_id": created_food_storage["storage_id"], "allocated_quantity": "50"},
            {"storage_id": second.json()["storage_id"], "allocated_quantity": "101"}
        ]}
    )

    assert response.status_code == 409
    assert response.json()["detail"].startswith("Only 100 g more ")
    assert await allocated_quantity(db_connection, created_food_storage["storage_id"]) == Decimal("200")
    assert await allocated_quantity(db_connection, second.json()["storage_id"]) == Decimal("0")

@pytest.mark.parametrize("allocations", [
    [],
    [{"storage_id": "same", "allocated_quantity": "1"}, {"storage_id": "same", "allocated_quantity": "2"}],
    [{"storage_id": "same", "allocated_quantity": "-1"}]
])
async def test_set_reserved_amounts_rejects_invalid_lists(
    client,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    created_meal,
    created_food_storage,
    allocations
):
    """
    Test
    1. The list needs at least one food, each food once, and no negative amounts
    """

    allocations = [{**allocation, "storage_id": created_food_storage["storage_id"]} for allocation in allocations]

    response = await client.patch(
        f"/households/{created_household.household_id}/meals/{created_meal['meal_id']}/allocations",
        headers = authenticated_user.headers,
        json = {"allocations": allocations}
    )

    assert response.status_code == 422

async def test_unknown_food_cannot_be_reserved(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    created_meal
):
    """
    Test
    1. Food not in the household is not found, and nothing is reserved
    """

    response = await client.patch(
        f"/households/{created_household.household_id}/meals/{created_meal['meal_id']}/allocations",
        headers = authenticated_user.headers,
        json = {"allocations": [{"storage_id": str(uuid4()), "allocated_quantity": "1"}]}
    )

    assert response.status_code == 404
    assert await db_connection.fetchval("SELECT COUNT(*) FROM food_allocations") == 0
