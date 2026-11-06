from datetime import datetime
from decimal import Decimal
from typing import Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.food.storage import FoodStorageResponse
from app.schemas.food.types import FoodCategory, FoodName, FoodState, FoodUnit, StorageLocation

ConversionQuantity = Field(
    gt = 0,
    max_digits = 12,
    decimal_places = 2,
    allow_inf_nan = False
)

# Create

class FoodConversionSource(BaseModel):
    """ Request: How much of one food at home was used, in that food's unit """

    model_config = ConfigDict(extra = "forbid")

    storage_id: UUID
    quantity: Decimal = ConversionQuantity

class FoodConversionCreate(BaseModel):
    """ Request: Make a new food from food at home, such as a curry from chicken and rice """

    model_config = ConfigDict(extra = "forbid")

    sources: list[FoodConversionSource] = Field(min_length = 1, max_length = 20)
    name: FoodName
    category: FoodCategory | None = None
    quantity: Decimal = ConversionQuantity
    unit: FoodUnit
    food_state: FoodState = "COOKED"
    is_opened: bool = False
    is_leftover: bool = False
    storage_location: StorageLocation | None = None

    @model_validator(mode = "after")
    def check_each_source_once(self) -> Self:

        if len({source.storage_id for source in self.sources}) != len(self.sources):
            raise ValueError("List each food once")

        return self

# Read

class FoodConversionLink(BaseModel):
    """ Response: Another food this one was made from, or was used to make """

    storage_id: UUID
    name: str
    quantity: Decimal
    unit: str
    created_at: datetime

class FoodConversionsResponse(BaseModel):
    """ Response: What a food was made from and what it went into """

    made_from: list[FoodConversionLink]
    used_for: list[FoodConversionLink]
    # Made food can be undone until it or any food it came from changes
    can_undo: bool

class FoodConversionUndoResponse(BaseModel):
    """ Response: The food put back when a conversion was undone """

    restored: list[FoodConversionLink]

class FoodConversionResponse(BaseModel):
    """ Response: The new food and what it was made from """

    storage: FoodStorageResponse
    made_from: list[FoodConversionLink]
