from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

# Create

class MealSuggestionCreate(BaseModel):
    """ Request: Say what you would like for a planned meal """

    model_config = ConfigDict(extra = "forbid", str_strip_whitespace = True)

    local_date: date
    description: str = Field(min_length = 1, max_length = 200)
    recipe_id: UUID | None = None

# Read

class MealSuggestionResponse(BaseModel):
    """ Response: A member's wish for a meal, and whether the meal caters for it """

    suggestion_id: UUID
    household_id: UUID
    meal_id: UUID
    meal_date: date
    meal_type: Literal["BREAKFAST", "LUNCH", "DINNER", "SNACK"]
    meal_description: str
    user_id: UUID
    user_name: str
    description: str
    recipe_id: UUID | None
    status: Literal["OPEN", "ACCEPTED", "DECLINED"]
    created_at: datetime
