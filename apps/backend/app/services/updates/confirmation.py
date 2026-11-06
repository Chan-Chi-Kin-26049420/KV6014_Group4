from datetime import date, timedelta
from uuid import UUID

from fastapi import HTTPException

from app.repositories.food import storage as storage_repository
from app.repositories.meals import (
    attendance as attendance_repository,
    meals as meal_repository,
)
from app.schemas.updates.intents import UpdateConfirmationChange
from app.schemas.updates.updates import (
    UpdateConfirmation,
    UpdateConfirmationResponse,
    UpdateSnapshots,
)
from app.services.food import (
    items as food_items,
    storage as food_storage,
)
from app.services.households.access import HouseholdAccess
from app.services.meals import attendance, changes as meal_changes, meals
from app.services.updates.validation import validate_update_actions

# Read

async def validate_update_records(
    household: HouseholdAccess,
    *,
    snapshots: UpdateSnapshots,
    changes: list[UpdateConfirmationChange]
) -> None:

    # Lock referenced records in a stable order before checking the reviewed versions
    storage_ids = sorted({str(change.storage_id) for change in changes if hasattr(change, "storage_id")})
    meal_ids = sorted({str(change.meal_id) for change in changes if hasattr(change, "meal_id")})

    for storage_id in storage_ids:

        record = await storage_repository.get_food_storage_by_storage_id_for_update(
            household.connection,
            household_id = household.household_id,
            storage_id = UUID(storage_id)
        )

        if record is None or record["updated_at"] != snapshots.storage.get(UUID(storage_id)):
            raise HTTPException(
                status_code = 409,
                detail = "Food records changed during review. Please submit your update again."
            )

        food_storage.validate_food_storage_available(record)

    for meal_id in meal_ids:

        record = await meal_repository.get_meal_by_id_for_update(
            household.connection,
            household_id = household.household_id,
            meal_id = UUID(meal_id)
        )

        if record is None or record["updated_at"] != snapshots.meals.get(UUID(meal_id)):
            raise HTTPException(
                status_code = 409,
                detail = "Meal records changed during review. Please submit your update again."
            )

        attendance.validate_meal_attendance(record)

        current_attendance = await attendance_repository.get_meal_attendance_by_user_id(
            household.connection,
            household_id = household.household_id,
            meal_id = UUID(meal_id),
            user_id = household.user_id
        )
        attendance_version = current_attendance["updated_at"] if current_attendance else None

        if UUID(meal_id) not in snapshots.attendance or attendance_version != snapshots.attendance[UUID(meal_id)]:
            raise HTTPException(
                status_code = 409,
                detail = "Your attendance changed during review. Please submit your update again."
            )

# Update

async def apply_update_change(household: HouseholdAccess, change: UpdateConfirmationChange) -> None:

    if change.action == "add_food":

        food_storage.validate_food_units(change.item.default_unit, change.storage.unit)
        item = await food_items.get_or_create_food_item(household, **change.item.model_dump())

        await food_storage.create_food_storage(
            household,
            fooditem_id = item["fooditem_id"],
            **change.storage.model_dump()
        )

    elif change.action in ("update_food", "consume_food", "discard_food"):

        if change.action == "update_food":

            await food_storage.update_food_storage(
                household,
                storage_id = change.storage_id,
                changes = change.changes.model_dump(exclude_unset = True)
            )

        else:

            await food_storage.decrease_food_storage_quantity(
                household,
                storage_id = change.storage_id,
                quantity = change.quantity,
                event_type = "CONSUMED" if change.action == "consume_food" else "DISCARDED"
            )

    elif change.action == "add_meal":

        meals.validate_meal_date(change.meal.meal_date, meals.earliest_local_date())
        await meals.create_meal(household, **change.meal.model_dump())

    elif change.action == "complete_meal":

        # Food used is recorded by the batch's own food changes, so reservations are released
        await meals.complete_meal(
            household,
            meal_id = change.meal_id,
            local_date = date.today() + timedelta(days = 1)
        )

    elif change.action == "update_meal":

        # Review checked the dates against the member's day; allow for any time zone here
        await meal_changes.update_meal(
            household,
            meal_id = change.meal_id,
            local_date = meals.earliest_local_date(),
            fields = change.get_fields()
        )

    elif change.action == "cancel_meal":

        await meal_changes.cancel_meal(household, meal_id = change.meal_id)

    elif change.action == "reserve_food":

        await meal_changes.update_food_allocations(
            household,
            meal_id = change.meal_id,
            amounts = {change.storage_id: change.quantity}
        )

    elif change.action == "set_attendance":

        await attendance.update_my_meal_attendance(
            household,
            meal_id = change.meal_id,
            attendance_status = change.attendance_status
        )

async def confirm_update_changes(
    household: HouseholdAccess,
    *,
    data: UpdateConfirmation
) -> UpdateConfirmationResponse:

    validate_update_actions(data.changes)

    # Save only the confirmed food and meal changes, all in one transaction
    async with household.connection.transaction():

        await validate_update_records(
            household,
            snapshots = data.snapshots,
            changes = data.changes
        )

        for change in data.changes:
            await apply_update_change(household, change)

        return UpdateConfirmationResponse(applied_count = len(data.changes))
