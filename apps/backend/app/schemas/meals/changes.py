from datetime import date, datetime
from decimal import Decimal
from typing import Any, Literal, Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.meals.meals import MealResponse, MealSummary

# Update

class MealUpdate(BaseModel):
    """ Request: Rename, reschedule or add remarks to a meal still to come; only the fields given change """

    model_config = ConfigDict(extra = "forbid", str_strip_whitespace = True)

    local_date: date
    meal_date: date | None = None
    meal_type: Literal["BREAKFAST", "LUNCH", "DINNER", "SNACK"] | None = None
    description: str | None = Field(default = None, min_length = 1, max_length = 200)
    remarks: str | None = Field(default = None, max_length = 1000)

    @model_validator(mode = "after")
    def check_changes(self) -> Self:

        if not self.model_fields_set - {"local_date"}:
            raise ValueError("Give at least one change")

        for name in ("meal_date", "meal_type", "description"):

            if name in self.model_fields_set and getattr(self, name) is None:
                raise ValueError(f"{name} cannot be cleared")

        return self

class FoodAllocationQuantity(BaseModel):
    """ Request: How much of one food the meal should have reserved; zero removes it """

    model_config = ConfigDict(extra = "forbid")

    storage_id: UUID
    allocated_quantity: Decimal = Field(
        ge = 0,
        max_digits = 12,
        decimal_places = 2,
        allow_inf_nan = False
    )

class FoodAllocationsUpdate(BaseModel):
    """ Request: Set the reserved amounts of several foods at once; food not listed stays as it is """

    model_config = ConfigDict(extra = "forbid")

    allocations: list[FoodAllocationQuantity] = Field(min_length = 1, max_length = 100)

    @model_validator(mode = "after")
    def check_each_food_once(self) -> Self:

        if len({allocation.storage_id for allocation in self.allocations}) != len(self.allocations):
            raise ValueError("List each food once")

        return self

# Read

class AffectedFood(BaseModel):
    """ Response: A food whose reservation changed, how much is free before and after, and its other planned meals """

    storage_id: UUID
    name: str
    unit: str
    # Positive when food was freed, negative when more was reserved
    freed: Decimal
    free_before: Decimal
    free_after: Decimal
    # Empty when the food has no other planned use and needs a new one
    other_meals: list[MealSummary]

class MealCancelResponse(BaseModel):
    """ Response: The cancelled meal and the food it no longer needs """

    meal: MealResponse
    released: list[AffectedFood]

class MealChangeResponse(BaseModel):
    """ Response: One recorded change to a meal; the app words it from the type and details """

    meal_change_id: UUID
    meal_id: UUID
    user_id: UUID | None
    user_name: str | None
    change_type: Literal[
        "RENAMED", "RESCHEDULED", "REMARKS_CHANGED", "CANCELLED",
        "FOOD_RESERVED", "FOOD_CHANGED", "FOOD_RELEASED", "RECIPE_CHOSEN"
    ]
    details: dict[str, Any]
    created_at: datetime
