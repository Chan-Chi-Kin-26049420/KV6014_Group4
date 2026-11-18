from datetime import date
from decimal import Decimal

from fastapi import HTTPException

from app.repositories.food import allocations as allocation_repository
from app.repositories.meals import attendance as attendance_repository
from app.schemas.updates.intents import UpdateInterpretation
from app.schemas.updates.updates import UpdateReviewResponse
from app.services.food import storage as food_storage
from app.services.food.intents import FoodQuantityError, resolve_food_reduction_intent
from app.services.households.access import HouseholdAccess
from app.services.meals import attendance as meal_attendance, meals
from app.services.updates.validation import validate_update_actions

FOOD_ACTIONS = ("update_food", "consume_food", "discard_food")
MEAL_ACTIONS = ("set_attendance", "complete_meal", "update_meal", "cancel_meal", "reserve_food")

# Read

async def review_update_changes(
    household: HouseholdAccess,
    *,
    data: UpdateInterpretation,
    local_date: date
) -> UpdateReviewResponse:

    validate_update_actions(data.changes)
    meals.validate_local_date(local_date)

    storage = await food_storage.get_available_food_storage_by_household_id(household)
    planned_meals = await meals.get_meals_by_household_id(household)

    reviewed = {
        "snapshots": empty_snapshots(),
        "storage": {},
        "available": storage,
        "reserved": await get_reserved_amounts(household)
    }
    resolved_changes = []
    calculations = []
    shortages = []
    questions = list(data.questions)

    for change in data.changes:

        reviewed_changes = [(change, None, None)]

        try:

            if change.action in FOOD_ACTIONS:
                reviewed_changes = await review_food_change(household, reviewed, change)

            elif change.action in MEAL_ACTIONS:
                await review_meal_change(household, reviewed, change, local_date)

            elif change.action == "add_food":
                food_storage.validate_food_units(change.item.default_unit, change.storage.unit)

            elif change.action == "add_meal":
                meals.validate_meal_date(change.meal.meal_date, local_date)

        except FoodQuantityError as error:

            questions.append(str(error))
            continue

        for change, calculation, shortage in reviewed_changes:
            resolved_changes.append(change)
            calculations.append(calculation)
            shortages.append(shortage)

    finishing = {str(change.meal_id) for change in resolved_changes if change.action == "complete_meal"}

    if questions:
        resolved_changes = []
        calculations = []
        shortages = []
        reviewed["snapshots"] = empty_snapshots()

    return UpdateReviewResponse(
        changes = resolved_changes,
        questions = questions[:10],
        snapshots = reviewed["snapshots"],
        calculations = calculations,
        shortages = shortages,
        food_options = [
            {
                "storage_id": record["storage_id"],
                "name": record["name"],
                "quantity": record["current_quantity"],
                "unit": record["unit"],
                "location": record["storage_location"],
                "is_opened": record["is_opened"],
                "food_state": record["food_state"],
                "is_leftover": record["is_leftover"]
            }
            for record in storage
        ],
        meal_options = [
            {
                "meal_id": record["meal_id"],
                "date": record["meal_date"],
                "type": record["meal_type"],
                "description": record["description"]
            }
            for record in planned_meals
            if meals.is_upcoming_meal(record, local_date)
            or (meals.is_unfinished_meal(record, local_date) and str(record["meal_id"]) in finishing)
        ]
    )

def empty_snapshots() -> dict:

    return {"storage": {}, "meals": {}, "attendance": {}}

async def get_reserved_amounts(household: HouseholdAccess) -> dict[tuple[str, str], Decimal]:

    reserved = {}

    for allocation in await allocation_repository.get_active_food_allocations_by_household_id(
        household.connection,
        household.household_id
    ):
        key = (str(allocation["meal_id"]), str(allocation["storage_id"]))
        reserved[key] = reserved.get(key, Decimal("0")) + Decimal(allocation["allocated_quantity"])

    return reserved

async def get_reviewed_storage(household: HouseholdAccess, reviewed: dict, storage_id) -> dict:

    key = str(storage_id)

    if key not in reviewed["storage"]:

        record = await food_storage.get_food_storage_by_storage_id(household, storage_id = storage_id)
        reviewed["storage"][key] = dict(record)
        reviewed["snapshots"]["storage"][key] = record["updated_at"].isoformat()

    record = reviewed["storage"][key]
    food_storage.validate_food_storage_available(record)

    return record

async def review_food_change(household: HouseholdAccess, reviewed: dict, change) -> list[tuple]:

    record = await get_reviewed_storage(household, reviewed, change.storage_id)

    if change.action == "update_food":

        quantity = change.changes.current_quantity
        food_storage.validate_food_storage_quantity(record, quantity)

        if quantity is None:
            return [(change, None, None)]

        record["current_quantity"] = quantity

        return [(change, None, food_storage.get_food_shortage(record))]

    quantity_mode = change.quantity_mode
    same_food = []
    base_quantity = record["current_quantity"]

    if quantity_mode in ("fraction", "all"):

        same_food = get_same_food_storage(reviewed, record)
        base_quantity += sum(other["current_quantity"] for other in same_food)

    change, calculation = resolve_food_reduction_intent(record, change, base_quantity = base_quantity)

    if quantity_mode == "amount" and change.quantity > record["current_quantity"]:
        same_food = get_same_food_storage(reviewed, record)

    at_home = record["current_quantity"] + sum(other["current_quantity"] for other in same_food)

    if change.quantity > at_home:
        raise FoodQuantityError(
            f"Only {Decimal(at_home).normalize():f} {record['unit']} {record['name']} is at home. "
            "How much was used or thrown away?"
        )

    status = "CONSUMED" if change.action == "consume_food" else "DISCARDED"
    wanted = change.quantity
    reviewed_changes = []

    for other in [record, *same_food]:

        if wanted <= 0:
            break

        target = await get_reviewed_storage(household, reviewed, other["storage_id"])
        used = min(wanted, target["current_quantity"])

        if used <= 0:
            continue

        wanted -= used
        target["current_quantity"] = food_storage.validate_food_reduction(target, used)
        target["status"] = food_storage.get_food_status_after_reduction(target["current_quantity"], status)

        reviewed_changes.append((
            change.model_copy(update = {"storage_id": target["storage_id"], "quantity": used}),
            calculation if target is record else None,
            food_storage.get_food_shortage(target)
        ))

    # A split amount is stored exactly, so rechecking cannot apply a fraction twice
    if len(reviewed_changes) > 1:

        reviewed_changes = [
            (reviewed_change, None, shortage)
            for reviewed_change, _, shortage in reviewed_changes
        ]

    return reviewed_changes

def get_same_food_storage(reviewed: dict, record: dict) -> list:

    same_food = []

    for available in reviewed["available"]:

        other = reviewed["storage"].get(str(available["storage_id"]), available)

        if other["storage_id"] == record["storage_id"] or other["status"] != "AVAILABLE" or other["current_quantity"] <= 0:
            continue

        if is_same_food_storage(record, other):
            same_food.append(other)

    return same_food

def is_same_food_storage(record, other) -> bool:

    return (
        other["fooditem_id"] == record["fooditem_id"]
        and other["unit"].casefold() == record["unit"].casefold()
        and other["storage_location"] == record["storage_location"]
        and other["is_opened"] == record["is_opened"]
        and other["food_state"] == record["food_state"]
        and other["is_leftover"] == record["is_leftover"]
        and (other["frozen_at"] is None) == (record["frozen_at"] is None)
    )

async def review_meal_change(household: HouseholdAccess, reviewed: dict, change, local_date: date) -> None:

    meal_id = str(change.meal_id)
    meal = await meals.get_meal_by_id(household, meal_id = change.meal_id)

    if change.action == "set_attendance":
        meal_attendance.validate_meal_attendance(meal, local_date = local_date)
    elif change.action == "complete_meal":
        meals.validate_meal_completion(meal, local_date)
    else:
        validate_meal_change(meal, change, local_date)

    if change.action == "reserve_food":
        await review_food_reservation(household, reviewed, change, meal)

    reviewed["snapshots"]["meals"][meal_id] = meal["updated_at"].isoformat()

    attendance = await attendance_repository.get_meal_attendance_by_user_id(
        household.connection,
        household_id = household.household_id,
        meal_id = change.meal_id,
        user_id = household.user_id
    )
    reviewed["snapshots"]["attendance"][meal_id] = attendance["updated_at"].isoformat() if attendance else None

async def review_food_reservation(household: HouseholdAccess, reviewed: dict, change, meal) -> None:

    food = await get_reviewed_storage(household, reviewed, change.storage_id)
    key = (str(change.meal_id), str(change.storage_id))
    current = reviewed["reserved"].get(key, Decimal("0"))
    free = max(Decimal(food["current_quantity"]) - Decimal(food["allocated_quantity"]), Decimal("0"))

    if change.quantity - current > free:
        raise FoodQuantityError(
            f"Only {(current + free).normalize():f} {food['unit']} {food['name']} can be reserved "
            f"for {meal['description']}. How much should it keep?"
        )

    food["allocated_quantity"] = Decimal(food["allocated_quantity"]) + change.quantity - current
    reviewed["reserved"][key] = change.quantity

def validate_meal_change(meal, change, local_date: date) -> None:

    if not meals.is_upcoming_meal(meal, local_date):
        raise HTTPException(
            status_code = 409,
            detail = "Only planned meals still to come can be changed. Please submit your update again."
        )

    if change.action == "update_meal" and change.meal_date is not None:
        meals.validate_meal_date(change.meal_date, local_date)
