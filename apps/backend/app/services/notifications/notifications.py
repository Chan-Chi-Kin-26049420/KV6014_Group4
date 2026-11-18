from json import dumps, loads
from uuid import UUID

from asyncpg import Connection, Record

from app.repositories.notifications import notifications
from app.schemas.notifications import NotificationPreference, NotificationResponse

NOTIFICATIONS_SHOWN = 50
NOTIFICATION_TYPES = ("MEAL_CHANGED", "INVITATION", "FAILED_LOGINS")

# Create

async def create_meal_change_notifications(
    connection: Connection,
    *,
    household_id: UUID,
    meal_change_id: UUID,
    changed_by: UUID
) -> None:

    await notifications.create_meal_change_notifications(
        connection,
        household_id = household_id,
        meal_change_id = meal_change_id,
        changed_by = changed_by
    )

async def create_invitation_notification(
    connection: Connection,
    *,
    household_id: UUID,
    invitation_id: UUID,
    user_id: UUID
) -> None:

    if not await is_notification_enabled(connection, user_id = user_id, notification_type = "INVITATION"):
        return

    await notifications.create_invitation_notification(
        connection,
        household_id = household_id,
        invitation_id = invitation_id,
        user_id = user_id
    )

async def create_failed_logins_notification(
    connection: Connection,
    *,
    user_id: UUID,
    failed_count: int,
    blocked_minutes: int
) -> None:

    await notifications.create_failed_logins_notification(
        connection,
        user_id = user_id,
        details = dumps({"failed_count": failed_count, "blocked_minutes": blocked_minutes})
    )

# Read

def get_notification_response(record: Record) -> NotificationResponse:

    meal = None

    if record["meal_id"] is not None:
        meal = {
            "meal_id": record["meal_id"],
            "date": record["meal_date"],
            "type": record["meal_type"],
            "description": record["meal_description"]
        }

    return NotificationResponse(
        notification_id = record["notification_id"],
        notification_type = record["notification_type"],
        household_id = record["household_id"],
        household_name = record["household_name"],
        details = loads(record["details"]),
        meal = meal,
        change_type = record["change_type"],
        change_details = loads(record["change_details"]) if record["change_details"] is not None else None,
        changed_by_name = record["changed_by_name"],
        invited_by_name = record["invited_by_name"],
        read = record["read_at"] is not None,
        created_at = record["created_at"]
    )

async def get_notifications_by_user_id(connection: Connection, *, user_id: UUID) -> dict:

    records = await notifications.get_notifications_by_user_id(
        connection,
        user_id = user_id,
        limit = NOTIFICATIONS_SHOWN
    )

    return {
        "unread_count": await notifications.count_unread_notifications(connection, user_id = user_id),
        "notifications": [get_notification_response(record) for record in records]
    }

async def get_notification_preferences_by_user_id(connection: Connection, *, user_id: UUID) -> list[NotificationPreference]:

    saved = {
        record["notification_type"]: record["enabled"]
        for record in await notifications.get_notification_preferences_by_user_id(connection, user_id)
    }

    return [
        NotificationPreference(notification_type = notification_type, enabled = saved.get(notification_type, True))
        for notification_type in NOTIFICATION_TYPES
    ]

async def is_notification_enabled(connection: Connection, *, user_id: UUID, notification_type: str) -> bool:

    preferences = await get_notification_preferences_by_user_id(connection, user_id = user_id)
    return next(preference.enabled for preference in preferences if preference.notification_type == notification_type)

# Update

async def update_notification_preferences(
    connection: Connection,
    *,
    user_id: UUID,
    preferences: list[NotificationPreference]
) -> list[NotificationPreference]:

    async with connection.transaction():

        for preference in preferences:
            await notifications.update_notification_preference(
                connection,
                user_id = user_id,
                notification_type = preference.notification_type,
                enabled = preference.enabled
            )

    return await get_notification_preferences_by_user_id(connection, user_id = user_id)

async def update_notifications_read(connection: Connection, *, user_id: UUID, notification_ids: list[UUID]) -> dict:

    await notifications.update_notifications_read(
        connection,
        user_id = user_id,
        notification_ids = notification_ids
    )

    return {"unread_count": await notifications.count_unread_notifications(connection, user_id = user_id)}
