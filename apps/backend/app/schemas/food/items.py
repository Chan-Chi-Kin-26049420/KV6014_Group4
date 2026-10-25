from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.schemas.food.types import FoodName, FoodCategory, FoodUnit

# Create

class FoodItemCreate(BaseModel):
    """ Request: Create a household-specific food item """

    model_config = ConfigDict(extra = "forbid")

    name: FoodName
    category: FoodCategory | None = None
    default_unit: FoodUnit

# Read

class FoodItemResponse(BaseModel):
    """ Response: Food item information """

    fooditem_id: UUID
    scope_household_id: UUID | None
    name: str
    category: str | None
    default_unit: str
    created_at: datetime
    updated_at: datetime
