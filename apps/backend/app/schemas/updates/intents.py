from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.food.intents import (
    FoodAdditionIntent,
    FoodChangeIntent,
    FoodReductionIntent,
    FoodReductionConfirmation,
)
from app.schemas.meals.intents import (
    FoodReservationIntent,
    MealAdditionIntent,
    MealAttendanceIntent,
    MealCancelIntent,
    MealChangeIntent,
    MealCompletionIntent,
)

UpdateIntent = Annotated[
    FoodAdditionIntent | FoodChangeIntent | FoodReductionIntent | 
    MealAdditionIntent | MealAttendanceIntent | MealCompletionIntent |
    MealChangeIntent | MealCancelIntent | FoodReservationIntent,
    Field(discriminator = "action")
]

UpdateConfirmationChange = Annotated[
    FoodAdditionIntent | FoodChangeIntent | FoodReductionConfirmation | 
    MealAdditionIntent | MealAttendanceIntent | MealCompletionIntent |
    MealChangeIntent | MealCancelIntent | FoodReservationIntent,
    Field(discriminator = "action")
]

ClarificationQuestion = Annotated[str, Field(min_length = 1, max_length = 1000)]

# Read

class UpdateInterpretation(BaseModel):
    """ Response: Interpreted intents before quantities are calculated """

    model_config = ConfigDict(extra = "forbid")

    changes: list[UpdateIntent] = Field(max_length = 20)
    questions: list[ClarificationQuestion] = Field(max_length = 10)
