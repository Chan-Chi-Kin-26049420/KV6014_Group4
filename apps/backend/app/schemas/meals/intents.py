from datetime import date
from decimal import Decimal
from typing import Literal, Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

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

class MealChangeIntent(BaseModel):
    """ Intent: Rename, reschedule or change the remarks of a meal still to come; empty fields stay as they are """

    model_config = ConfigDict(extra = "forbid", str_strip_whitespace = True)

    action: Literal["update_meal"]
    meal_id: UUID
    meal_date: date | None = None
    meal_type: Literal["BREAKFAST", "LUNCH", "DINNER", "SNACK"] | None = None
    description: str | None = Field(default = None, min_length = 1, max_length = 200)
    # An empty text removes the remarks
    remarks: str | None = Field(default = None, max_length = 1000)

    @model_validator(mode = "after")
    def check_changes(self) -> Self:

        if all(getattr(self, name) is None for name in ("meal_date", "meal_type", "description", "remarks")):
            raise ValueError("Give at least one change to the meal")

        return self

    def get_fields(self) -> dict:
        """ The changed fields, as the meal update service takes them """

        return {
            name: getattr(self, name)
            for name in ("meal_date", "meal_type", "description", "remarks")
            if getattr(self, name) is not None
        }

class MealCancelIntent(BaseModel):
    """ Intent: Cancel a planned meal; its reserved food is freed """

    model_config = ConfigDict(extra = "forbid")

    action: Literal["cancel_meal"]
    meal_id: UUID

class FoodReservationIntent(BaseModel):
    """ Intent: Set how much of one food a planned meal keeps; 0 frees it """

    model_config = ConfigDict(extra = "forbid")

    action: Literal["reserve_food"]
    meal_id: UUID
    storage_id: UUID
    # The total for this meal in the food's own unit, not an amount to add
    quantity: Decimal = Field(
        ge = 0,
        max_digits = 12,
        decimal_places = 2,
        allow_inf_nan = False
    )
