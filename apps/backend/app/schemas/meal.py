from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

AttendanceStatus = Literal["ATTENDING", "NOT_ATTENDING"]

class MealCreate(BaseModel):
    """ Request: Create meal record """

    model_config = ConfigDict(extra = "forbid")

    meal_date: date
    meal_type: Literal["BREAKFAST", "LUNCH", "DINNER", "SNACK"]
    description: str = Field(min_length = 1, max_length = 200)
    recipe_id: UUID | None = None
    remarks: str | None = None

class MealResponse(BaseModel):
    """ Response: Meal information """

    meal_id: UUID
    household_id: UUID
    recipe_id: UUID | None
    meal_date: date
    meal_type: Literal["BREAKFAST", "LUNCH", "DINNER", "SNACK"]
    description: str
    remarks: str | None
    status: Literal["PLANNED", "COMPLETED", "CANCELLED"]
    created_at: datetime
    updated_at: datetime

class MealAttendanceUpdate(BaseModel):
    """ Request: Record user's meal attendance """

    model_config = ConfigDict(extra = "forbid")

    attendance_status: AttendanceStatus

class MealAttendanceResponse(BaseModel):
    """ Response: Meal attendance information """

    meal_id: UUID
    household_id: UUID
    user_id: UUID
    attendance_status: AttendanceStatus
    created_at: datetime
    updated_at: datetime