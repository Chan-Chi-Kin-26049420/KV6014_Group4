from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.schemas.meals.attendance import MealAttendanceUpdate
from app.schemas.meals.meals import MealCreate

# Create

class MealAdditionIntent(BaseModel):
    """ Intent: Add a meal to the household plan """

    model_config = ConfigDict(extra = "forbid")

    action: Literal["add_meal"]
    meal: MealCreate

# Update

class MealAttendanceIntent(MealAttendanceUpdate):
    """ Intent: Change the current user's meal attendance """

    action: Literal["set_attendance"]
    meal_id: UUID
