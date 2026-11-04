from datetime import date, datetime
from typing import Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.food.intents import FoodQuantityCalculation
from app.schemas.food.storage import FoodShortage, FoodStorageSummary
from app.schemas.meals.meals import MealSummary
from app.schemas.updates.intents import ClarificationQuestion, UpdateConfirmationChange, UpdateIntent

# Create

class ClarificationAnswer(BaseModel):
    """ A question and the user's answer, retained only in the current draft """

    model_config = ConfigDict(extra = "forbid", str_strip_whitespace = True)

    question: str = Field(min_length = 1, max_length = 1000)
    answer: str = Field(min_length = 1, max_length = 1000)
    selected_storage_id: UUID | None = None
    selected_meal_id: UUID | None = None

    @model_validator(mode = "after")
    def validate_selected_record(self) -> Self:

        if self.selected_storage_id is not None and self.selected_meal_id is not None:
            raise ValueError("Choose one record for each clarification answer")

        return self

class UpdateInterpretationRequest(BaseModel):
    """ Request: Interpret a written household update """

    model_config = ConfigDict(extra = "forbid", str_strip_whitespace = True)

    text: str = Field(min_length = 1, max_length = 4000)
    local_date: date
    clarifications: list[ClarificationAnswer] = Field(default_factory = list, max_length = 50)

# Read

class UpdateSnapshots(BaseModel):
    """ Versions of existing records when the changes were suggested """

    model_config = ConfigDict(extra = "forbid")

    storage: dict[UUID, datetime]
    meals: dict[UUID, datetime]
    attendance: dict[UUID, datetime | None]

class UpdateReviewResponse(BaseModel):
    """ Response: Suggested changes kept in the app until confirmation """

    model_config = ConfigDict(extra = "forbid")

    changes: list[UpdateConfirmationChange] = Field(max_length = 20)
    questions: list[ClarificationQuestion] = Field(max_length = 10)
    snapshots: UpdateSnapshots
    food_options: list[FoodStorageSummary] = Field(default_factory = list)
    meal_options: list[MealSummary] = Field(default_factory = list)
    calculations: list[FoodQuantityCalculation | None] = Field(default_factory = list)
    shortages: list[FoodShortage | None] = Field(default_factory = list)

class UpdateConfirmationResponse(BaseModel):
    """ Response: Number of changes saved by this confirmation """

    applied_count: int

# Update

class UpdateReview(BaseModel):
    """ Request: Check user edits before showing the final confirmation """

    model_config = ConfigDict(extra = "forbid")

    changes: list[UpdateIntent] = Field(min_length = 1, max_length = 20)
    local_date: date

class UpdateConfirmation(BaseModel):
    """ Request: Save the changes reviewed and edited by the user """

    model_config = ConfigDict(extra = "forbid")

    changes: list[UpdateConfirmationChange] = Field(min_length = 1, max_length = 20)
    snapshots: UpdateSnapshots
