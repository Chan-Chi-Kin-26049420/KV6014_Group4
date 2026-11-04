from datetime import date

from app.repositories.meals import attendance as attendance_repository
from app.schemas.updates.intents import UpdateInterpretation
from app.schemas.updates.updates import UpdateReviewResponse
from app.services.food import storage as food_storage
from app.services.food.intents import FoodQuantityError, resolve_food_reduction_intent
from app.services.households.access import HouseholdAccess
from app.services.meals import attendance as meal_attendance, meals
from app.services.updates.validation import validate_update_actions

# Read

async def review_update_changes(
    household: HouseholdAccess,
    *,
    data: UpdateInterpretation,
    local_date: date
) -> UpdateReviewResponse:

    validate_update_actions(data.changes)

    # Read current records for review
    storage = await food_storage.get_available_food_storage_by_household_id(household)
    planned_meals = await meals.get_meals_by_household_id(household)

    snapshots = {"storage": {}, "meals": {}, "attendance": {}}
    reviewed_storage = {}
    resolved_changes = []
    calculations = []
    shortages = []
    questions = list(data.questions)

    for change in data.changes:

        calculation = None
        shortage = None

        if change.action in ("update_food", "consume_food", "discard_food"):

            storage_id = str(change.storage_id)

            # Read current stock after interpretation and check the batch in order
            if storage_id not in reviewed_storage:

                record = await food_storage.get_food_storage_by_storage_id(
                    household,
                    storage_id = change.storage_id
                )
                reviewed_storage[storage_id] = dict(record)
                snapshots["storage"][storage_id] = record["updated_at"].isoformat()

            record = reviewed_storage[storage_id]

            food_storage.validate_food_storage_available(record)

            if change.action in ("consume_food", "discard_food"):

                try:

                    change, calculation = resolve_food_reduction_intent(record, change)

                except FoodQuantityError as error:

                    questions.append(str(error))
                    continue

            if change.action == "update_food":
                quantity = change.changes.current_quantity
                food_storage.validate_food_storage_quantity(record, quantity)
            else:
                quantity = food_storage.validate_food_reduction(record, change.quantity)

            # Project earlier changes without writing to the database
            if quantity is not None:

                record["current_quantity"] = quantity

                if change.action in ("consume_food", "discard_food"):
                    record["status"] = food_storage.get_food_status_after_reduction(
                        quantity,
                        "CONSUMED" if change.action == "consume_food" else "DISCARDED"
                    )

                # Warn when this change leaves less than the meals have reserved
                shortage = food_storage.get_food_shortage(record)

        elif change.action in ("set_attendance", "complete_meal"):

            meal_id = str(change.meal_id)

            record = await meals.get_meal_by_id(household, meal_id = change.meal_id)

            if change.action == "set_attendance":
                meal_attendance.validate_meal_attendance(record, local_date = local_date)
            else:
                meals.validate_meal_completion(record, local_date)

            snapshots["meals"][meal_id] = record["updated_at"].isoformat()
            current_attendance = await attendance_repository.get_meal_attendance_by_user_id(
                household.connection,
                household_id = household.household_id,
                meal_id = change.meal_id,
                user_id = household.user_id
            )
            snapshots["attendance"][meal_id] = current_attendance["updated_at"].isoformat() if current_attendance else None

        elif change.action == "add_food":
            food_storage.validate_food_units(change.item.default_unit, change.storage.unit)

        elif change.action == "add_meal":
            meals.validate_meal_date(change.meal.meal_date, local_date)

        resolved_changes.append(change)
        calculations.append(calculation)
        shortages.append(shortage)

    if questions:
        resolved_changes = []
        calculations = []
        shortages = []
        snapshots = {"storage": {}, "meals": {}, "attendance": {}}

    return UpdateReviewResponse(
        changes = resolved_changes,
        questions = questions[:10],
        snapshots = snapshots,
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
        ]
    )
