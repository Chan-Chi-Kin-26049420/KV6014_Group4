from json import dumps
from uuid import UUID

from app.repositories.meals import changes
from app.services.households.access import HouseholdAccess
from app.services.notifications.notifications import create_meal_change_notifications

NOTIFIED_CHANGE_TYPES = {
    "CREATED",
    "RESCHEDULED",
    "CANCELLED",
    "RECIPE_CHOSEN",
    "ATTENDANCE_CHANGED",
    "WISH_ADDED",
    "WISH_DECLINED",
}

# Create

async def create_meal_change(
    household: HouseholdAccess,
    *,
    meal_id: UUID,
    change_type: str,
    details: dict
) -> None:

    record = await changes.create_meal_change(
        household.connection,
        household_id = household.household_id,
        meal_id = meal_id,
        user_id = household.user_id,
        change_type = change_type,
        details = dumps(details, default = str)
    )

    if change_type not in NOTIFIED_CHANGE_TYPES:
        return

    await create_meal_change_notifications(
        household.connection,
        household_id = household.household_id,
        meal_change_id = record["meal_change_id"],
        changed_by = household.user_id
    )
