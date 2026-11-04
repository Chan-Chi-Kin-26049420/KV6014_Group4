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

class MealCompletionIntent(BaseModel):
    """ Intent: Mark a planned meal finished; food used is recorded by separate food changes """

    model_config = ConfigDict(extra = "forbid")

    action: Literal["complete_meal"]
    meal_id: UUID
