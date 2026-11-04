from decimal import Decimal
from json import loads
from uuid import UUID

import pytest

pytestmark = pytest.mark.anyio

# Create

@pytest.mark.parametrize("amount, expected", [
    ({"quantity_mode": "fraction", "quantity": "0.5"}, "250"),
    ({"quantity_mode": "all"}, "500"),
    ({"quantity": "0.1", "unit": "kg"}, "100")
])
async def test_interpretation_resolves_quantity_in_backend(
    client, db_connection, authenticated_user, created_household, whole_food_storage,
    update_provider, amount, expected
):
    """
    Test
    1. Backend code calculates fractions, all stock and known unit conversions
    2. Review does not write; confirmation applies the displayed absolute quantity
    """

    update_provider.create_json_response.return_value = {
        "changes": [{"action": "consume_food", "storage_id": whole_food_storage["storage_id"], **amount}],
        "questions": []
    }
    base = f"/households/{created_household.household_id}/updates"
    response = await client.post(
        f"{base}/interpret", headers = authenticated_user.headers,
        json = {"text": "Use some rice", "local_date": "2026-10-20"}
    )

    assert response.status_code == 200, response.text
    interpreted = response.json()
    assert Decimal(interpreted["changes"][0]["quantity"]) == Decimal(expected)
    assert "quantity_mode" not in interpreted["changes"][0]
    assert await db_connection.fetchval("SELECT current_quantity FROM food_storage") == Decimal("500")

    if amount.get("quantity_mode") in ("fraction", "all"):
        assert Decimal(interpreted["calculations"][0]["base_quantity"]) == Decimal("500")
        assert interpreted["calculations"][0]["unit"] == "g"

    saved = await client.post(
        f"{base}/confirm", headers = authenticated_user.headers,
        json = {"changes": interpreted["changes"], "snapshots": interpreted["snapshots"]}
    )
    assert saved.status_code == 200, saved.text
    assert await db_connection.fetchval("SELECT current_quantity FROM food_storage") == Decimal("500") - Decimal(expected)

@pytest.mark.parametrize("amount", [
    {"quantity_mode": "fraction", "quantity": "0.5"},
    {"quantity": "0.5", "unit": "pack"}
])
async def test_interpretation_asks_about_precision_and_package_size(
    client, db_connection, authenticated_user, created_household, created_food_storage, update_provider, amount
):
    """
    Test
    1. A half requiring three decimals is not silently rounded
    2. Half a pack is not treated as half the stock or converted using a guessed size
    """

    update_provider.create_json_response.return_value = {
        "changes": [{"action": "consume_food", "storage_id": created_food_storage["storage_id"], **amount}],
        "questions": []
    }
    response = await client.post(
        f"/households/{created_household.household_id}/updates/interpret",
        headers = authenticated_user.headers,
        json = {"text": "Use half", "local_date": "2026-10-20"}
    )

    assert response.status_code == 200, response.text
    assert response.json()["questions"]
    assert response.json()["changes"] == []
    assert response.json()["snapshots"] == {"storage": {}, "meals": {}, "attendance": {}}
    assert await db_connection.fetchval("SELECT current_quantity FROM food_storage") == Decimal("500.25")

async def test_clarification_keeps_original_update_and_answers(
    client, db_connection, authenticated_user, created_household, created_food_storage, update_provider, proposed_changes
):
    """
    Test
    1. Successive answers are supplied with the original update and earlier questions
    2. No part of the mixed update is saved while clarification remains
    3. The final changes still requires explicit confirmation
    """

    first_question = "Which rice record do you mean?"
    second_question = "How many grams did you use?"
    update_provider.create_json_response.side_effect = [
        {"changes": proposed_changes, "questions": [first_question]},
        {"changes": [], "questions": [second_question]},
        {"changes": proposed_changes, "questions": []}
    ]
    path = f"/households/{created_household.household_id}/updates/interpret"
    data = {"text": "Bought carrots, used rice and changed dinner attendance", "local_date": "2026-10-20"}
    first = await client.post(path, headers = authenticated_user.headers, json = data)
    assert first.status_code == 200
    assert first.json()["changes"] == []

    data["clarifications"] = [{"question": first_question, "answer": "The opened rice in the fridge", "selected_storage_id": created_food_storage["storage_id"]}]
    second = await client.post(path, headers = authenticated_user.headers, json = data)
    assert second.status_code == 200
    assert second.json()["questions"] == [second_question]
    assert await db_connection.fetchval("SELECT COUNT(*) FROM food_storage") == 1

    data["clarifications"].append({"question": second_question, "answer": "100 g"})
    final = await client.post(path, headers = authenticated_user.headers, json = data)
    assert final.status_code == 200, final.text
    assert len(final.json()["changes"]) == 4
    context = loads(update_provider.create_json_response.await_args.kwargs["user_prompt"])
    assert context["text"] == data["text"]
    assert context["local_date"] == data["local_date"]
    assert context["clarifications"] == data["clarifications"]
    assert await db_connection.fetchval("SELECT COUNT(*) FROM food_storage") == 1
    assert await db_connection.fetchval("SELECT COUNT(*) FROM meal_attendance") == 0

    saved = await client.post(
        f"/households/{created_household.household_id}/updates/confirm",
        headers = authenticated_user.headers,
        json = {"changes": final.json()["changes"], "snapshots": final.json()["snapshots"]}
    )
    assert saved.status_code == 200
    assert saved.json()["applied_count"] == 4

@pytest.mark.parametrize("clarifications", [
    [{"question": "Which food?", "answer": " "}],
    [{"question": "Which food?", "answer": "x" * 1001}],
    [{"question": "Which food?", "answer": "Rice"}] * 51,
    [{"question": "Which record?", "answer": "Rice", "selected_storage_id": "11111111-1111-4111-8111-111111111111", "selected_meal_id": "22222222-2222-4222-8222-222222222222"}]
])
async def test_clarification_limits(
    client, authenticated_user, created_household, update_provider, clarifications
):
    """
    Test
    1. Empty answers and excessive clarification payloads are rejected before the provider call
    """

    response = await client.post(
        f"/households/{created_household.household_id}/updates/interpret",
        headers = authenticated_user.headers,
        json = {"text": "Use rice", "local_date": "2026-10-20", "clarifications": clarifications}
    )

    assert response.status_code == 422
    update_provider.create_json_response.assert_not_awaited()

# Read

async def test_review_projects_fraction_after_earlier_changes(
    client, db_connection, authenticated_user, created_household, whole_food_storage, update_provider
):
    """
    Test
    1. Half means half of the quantity remaining after preceding actions in the batch
    2. Checking edited changes neither calls Qwen nor writes quantities
    """

    storage_id = whole_food_storage["storage_id"]
    response = await client.post(
        f"/households/{created_household.household_id}/updates/review",
        headers = authenticated_user.headers,
        json = {
            "local_date": "2026-10-20",
            "changes": [
                {"action": "consume_food", "storage_id": storage_id, "quantity": "100"},
                {"action": "discard_food", "storage_id": storage_id, "quantity_mode": "fraction", "quantity": "0.5"}
            ]
        }
    )

    assert response.status_code == 200, response.text
    assert Decimal(response.json()["changes"][1]["quantity"]) == Decimal("200")
    assert Decimal(response.json()["calculations"][1]["base_quantity"]) == Decimal("400")
    assert await db_connection.fetchval("SELECT current_quantity FROM food_storage") == Decimal("500")
    update_provider.create_json_response.assert_not_awaited()

async def test_review_changed_target_recalculates_fraction(
    client, db_connection, authenticated_user, created_household, created_food_item,
    whole_food_storage, created_meal, update_provider
):
    """
    Test
    1. Selecting another stock record recalculates the fraction using that record
    2. The result includes review options and versions for the selected targets
    """

    base = f"/households/{created_household.household_id}"
    second = await client.post(
        f"{base}/food/storage", headers = authenticated_user.headers,
        json = {"fooditem_id": created_food_item["fooditem_id"], "current_quantity": "800", "unit": "g", "storage_location": "Freezer"}
    )
    assert second.status_code == 201
    data = {
        "local_date": "2026-10-20",
        "changes": [{"action": "consume_food", "storage_id": whole_food_storage["storage_id"], "quantity_mode": "fraction", "quantity": "0.5"}]
    }
    first = await client.post(f"{base}/updates/review", headers = authenticated_user.headers, json = data)
    assert first.status_code == 200
    assert Decimal(first.json()["changes"][0]["quantity"]) == Decimal("250")
    data["changes"][0]["storage_id"] = second.json()["storage_id"]
    data["changes"].append({"action": "set_attendance", "meal_id": created_meal["meal_id"], "attendance_status": "ATTENDING"})
    reviewed = await client.post(f"{base}/updates/review", headers = authenticated_user.headers, json = data)

    assert reviewed.status_code == 200, reviewed.text
    review = reviewed.json()
    assert Decimal(review["changes"][0]["quantity"]) == Decimal("400")
    assert set(review["snapshots"]["storage"]) == {second.json()["storage_id"]}
    assert set(review["snapshots"]["meals"]) == {created_meal["meal_id"]}
    assert len(review["food_options"]) == 2
    assert await db_connection.fetchval("SELECT SUM(current_quantity) FROM food_storage") == Decimal("1300")
    update_provider.create_json_response.assert_not_awaited()

async def test_review_requires_membership_and_scoped_records(
    client, db_connection, authenticated_user, another_user, created_household,
    another_household, another_household_food_item, created_food_storage, update_provider
):
    """
    Test
    1. Anonymous and non-member requests cannot review household records
    2. A member cannot select another household's stock or receive it as an option
    """

    other = await client.post(
        f"/households/{another_household.household_id}/food/storage", headers = another_user.headers,
        json = {"fooditem_id": another_household_food_item["fooditem_id"], "current_quantity": "100", "unit": "g"}
    )
    assert other.status_code == 201
    path = f"/households/{created_household.household_id}/updates/review"
    data = {"local_date": "2026-10-20", "changes": [{"action": "consume_food", "storage_id": created_food_storage["storage_id"], "quantity": "10"}]}

    assert (await client.post(path, json = data)).status_code == 401
    assert (await client.post(path, headers = another_user.headers, json = data)).status_code == 403
    own = await client.post(path, headers = authenticated_user.headers, json = data)
    assert own.status_code == 200
    assert {option["storage_id"] for option in own.json()["food_options"]} == {created_food_storage["storage_id"]}
    data["changes"][0]["storage_id"] = other.json()["storage_id"]
    rejected = await client.post(path, headers = authenticated_user.headers, json = data)
    assert rejected.status_code == 404
    assert await db_connection.fetchval("SELECT current_quantity FROM food_storage WHERE storage_id = $1", UUID(other.json()["storage_id"])) == Decimal("100")
    clarification = await client.post(
        f"/households/{created_household.household_id}/updates/interpret", headers = authenticated_user.headers,
        json = {
            "text": "Use rice", "local_date": "2026-10-20",
            "clarifications": [{"question": "Which rice?", "answer": "This record", "selected_storage_id": other.json()["storage_id"]}]
        }
    )
    assert clarification.status_code == 409
    update_provider.create_json_response.assert_not_awaited()

@pytest.mark.parametrize("fields", [
    {"quantity_mode": "fraction", "quantity": "1.1"},
    {"quantity_mode": "fraction", "quantity": "0"},
    {"quantity_mode": "fraction", "quantity": "0.5", "unit": "g"},
    {"quantity_mode": "all", "quantity": "100"},
    {"quantity_mode": "amount"}
])
async def test_review_rejects_invalid_quantity_modes(
    client, authenticated_user, created_household, created_food_storage, fields
):
    """
    Test
    1. Invalid fractions and conflicting quantity fields cannot reach application logic
    """

    response = await client.post(
        f"/households/{created_household.household_id}/updates/review",
        headers = authenticated_user.headers,
        json = {"local_date": "2026-10-20", "changes": [{"action": "consume_food", "storage_id": created_food_storage["storage_id"], **fields}]}
    )

    assert response.status_code == 422

# Update

@pytest.mark.parametrize("action", ["consume_food", "discard_food"])
@pytest.mark.parametrize("amount", [
    {"quantity_mode": "fraction", "quantity": "0.5"},
    {"quantity_mode": "all"},
    {"quantity": "0.1", "unit": "kg"}
])
async def test_confirmation_rejects_unresolved_quantity(
    client, db_connection, authenticated_user, created_household, whole_food_storage,
    update_provider, action, amount
):
    """
    Test
    1. Review resolves fractions, all stock and units into an exact amount
    2. Confirmation rejects unresolved input even with valid reviewed versions
    3. Rejected confirmation leaves stock and history unchanged without calling Qwen
    """

    base = f"/households/{created_household.household_id}/updates"
    change = {"action": action, "storage_id": whole_food_storage["storage_id"], **amount}
    reviewed = await client.post(
        f"{base}/review",
        headers = authenticated_user.headers,
        json = {"local_date": "2026-10-20", "changes": [change]}
    )

    assert reviewed.status_code == 200, reviewed.text
    history_count = await db_connection.fetchval("SELECT COUNT(*) FROM food_history")

    response = await client.post(
        f"{base}/confirm",
        headers = authenticated_user.headers,
        json = {"changes": [change], "snapshots": reviewed.json()["snapshots"]}
    )

    assert response.status_code == 422
    assert await db_connection.fetchval("SELECT current_quantity FROM food_storage") == Decimal("500")
    assert await db_connection.fetchval("SELECT COUNT(*) FROM food_history") == history_count
    update_provider.create_json_response.assert_not_awaited()

async def test_fraction_confirmation_requires_reviewed_version(
    client, db_connection, authenticated_user, created_household, whole_food_storage
):
    """
    Test
    1. A changed stock record cannot silently recalculate a reviewed fraction at save time
    """

    base = f"/households/{created_household.household_id}"
    review = await client.post(
        f"{base}/updates/review", headers = authenticated_user.headers,
        json = {"local_date": "2026-10-20", "changes": [{"action": "consume_food", "storage_id": whole_food_storage["storage_id"], "quantity_mode": "fraction", "quantity": "0.5"}]}
    )
    assert review.status_code == 200
    changed = await client.patch(
        f"{base}/food/storage/{whole_food_storage['storage_id']}", headers = authenticated_user.headers,
        json = {"current_quantity": "600"}
    )
    assert changed.status_code == 200
    saved = await client.post(
        f"{base}/updates/confirm", headers = authenticated_user.headers,
        json = {"changes": review.json()["changes"], "snapshots": review.json()["snapshots"]}
    )

    assert saved.status_code == 409
    assert await db_connection.fetchval("SELECT current_quantity FROM food_storage") == Decimal("600")
