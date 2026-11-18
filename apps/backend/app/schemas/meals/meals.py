from datetime import date, datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

# Create

class MealCreate(BaseModel):
    """ Request: Create meal record """

    model_config = ConfigDict(extra = "forbid", str_strip_whitespace = True)

    meal_date: date
    meal_type: Literal["BREAKFAST", "LUNCH", "DINNER", "SNACK"]
    description: str = Field(min_length = 1, max_length = 200)
    recipe_id: UUID | None = None
    remarks: str | None = Field(default = None, max_length = 1000)

class MealCreateRequest(MealCreate):
    """ Request: Create a meal, with the user's local date """

    local_date: date

# Read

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

class MealListResponse(MealResponse):
    """ Response: Meal information with attendance count """

    attending_count: int

class MealSummary(BaseModel):
    """ Response: Short summary of a planned meal """

    meal_id: UUID
    date: date
    type: str
    description: str

# Update

class MealFoodUse(BaseModel):
    """ Request: How much of one reserved food the meal actually used """

    model_config = ConfigDict(extra = "forbid")

    allocation_id: UUID
    quantity: Decimal = Field(
        ge = 0,
        max_digits = 12,
        decimal_places = 2,
        allow_inf_nan = False
    )

class MealCompletion(BaseModel):
    """ Request: Mark a meal finished and record the reserved food it used """

    model_config = ConfigDict(extra = "forbid")

    local_date: date
    used: list[MealFoodUse] = Field(max_length = 100)
