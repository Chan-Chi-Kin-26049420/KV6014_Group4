from fastapi import APIRouter

from app.api.dependencies import CurrentUser, DatabaseConnection
from app.schemas.notifications import (
    NotificationPreference,
    NotificationPreferencesUpdate,
    NotificationsRead,
    NotificationsReadResponse,
    NotificationsResponse,
)
from app.services.notifications import notifications

router = APIRouter(
    prefix = "/users/me/notifications",
    tags = ["Notifications"]
)

# Read

@router.get("", response_model = NotificationsResponse)
async def get_my_notifications(
    connection: DatabaseConnection,
    user: CurrentUser
):

    return await notifications.get_notifications_by_user_id(
        connection, 
        user_id = user.user_id
    )

@router.get("/preferences", response_model = list[NotificationPreference])
async def get_my_notification_preferences(
    connection: DatabaseConnection,
    user: CurrentUser
):

    return await notifications.get_notification_preferences_by_user_id(
        connection, 
        user_id = user.user_id
    )

# Update

@router.put("/preferences", response_model = list[NotificationPreference])
async def update_my_notification_preferences(
    connection: DatabaseConnection,
    user: CurrentUser,
    data: NotificationPreferencesUpdate
):

    return await notifications.update_notification_preferences(
        connection,
        user_id = user.user_id,
        preferences = data.preferences
    )

@router.post("/read", response_model = NotificationsReadResponse)
async def read_my_notifications(
    connection: DatabaseConnection,
    user: CurrentUser,
    data: NotificationsRead
):

    return await notifications.update_notifications_read(
        connection,
        user_id = user.user_id,
        notification_ids = data.notification_ids
    )
