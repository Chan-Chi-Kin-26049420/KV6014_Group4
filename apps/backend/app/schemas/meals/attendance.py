from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict

AttendanceStatus = Literal["ATTENDING", "NOT_ATTENDING"]

# Read

class MealAttendanceResponse(BaseModel):
    """ Response: Meal attendance information """

    meal_id: UUID
    household_id: UUID
    user_id: UUID
    attendance_status: AttendanceStatus
    created_at: datetime
    updated_at: datetime

# Update

class MealAttendanceUpdate(BaseModel):
    """ Request: Record user's meal attendance """

    model_config = ConfigDict(extra = "forbid")

    attendance_status: AttendanceStatus
