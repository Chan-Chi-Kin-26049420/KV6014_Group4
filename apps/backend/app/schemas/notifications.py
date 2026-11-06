from datetime import datetime
from typing import Any, Literal, Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.meals.meals import MealSummary

NotificationType = Literal["MEAL_CHANGED", "FAILED_LOGINS"]

# Read

class NotificationResponse(BaseModel):
    """ Response: One message to the member; the app words it from the type and details """

    notification_id: UUID
    notification_type: NotificationType
    household_id: UUID | None
    household_name: str | None
    # For failed sign-ins: how many and when the account can be tried again
    details: dict[str, Any]
    # For meal changes: the meal and what changed, worded the same way as the meal's own history
    meal: MealSummary | None
    change_type: str | None
    change_details: dict[str, Any] | None
    changed_by_name: str | None
    read: bool
    created_at: datetime

class NotificationsResponse(BaseModel):
    """ Response: The latest messages and how many are unread """

    unread_count: int
    notifications: list[NotificationResponse]

class NotificationPreference(BaseModel):
    """ Request and response: Whether the member wants one type of message """

    model_config = ConfigDict(extra = "forbid")

    notification_type: NotificationType
    enabled: bool

# Update

class NotificationPreferencesUpdate(BaseModel):
    """ Request: Turn types of message on or off; types not listed stay as they are """

    model_config = ConfigDict(extra = "forbid")

    preferences: list[NotificationPreference] = Field(min_length = 1, max_length = 10)

    @model_validator(mode = "after")
    def check_each_type_once(self) -> Self:

        if len({preference.notification_type for preference in self.preferences}) != len(self.preferences):
            raise ValueError("List each type once")

        return self

class NotificationsRead(BaseModel):
    """ Request: Mark messages as read """

    model_config = ConfigDict(extra = "forbid")

    notification_ids: list[UUID] = Field(min_length = 1, max_length = 100)

    @model_validator(mode = "after")
    def check_each_once(self) -> Self:

        if len(set(self.notification_ids)) != len(self.notification_ids):
            raise ValueError("List each message once")

        return self

class NotificationsReadResponse(BaseModel):
    """ Response: How many messages are still unread """

    unread_count: int
