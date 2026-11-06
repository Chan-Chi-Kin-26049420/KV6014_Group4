from datetime import date, datetime
from decimal import Decimal
from typing import Self
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

from app.schemas.food.types import (
    FoodUnit,
    StorageLocation,
    FoodState,
    StorageStatus,
)

# Create

class FoodStorageDetails(BaseModel):

    model_config = ConfigDict(extra = "forbid")

    current_quantity: Decimal = Field(
        gt = 0,
        max_digits = 12,
        decimal_places = 2,
        allow_inf_nan = False
    )

    unit: FoodUnit
    is_opened: bool = False
    food_state: FoodState = "RAW"
    is_leftover: bool = False
    storage_location: StorageLocation | None = None

class FoodStorageCreate(FoodStorageDetails):
    """ Request: Create a food storage record """

    fooditem_id: UUID

# Read

class FoodStorageResponse(BaseModel):
    """ Response: Household food storage information """

    storage_id: UUID
    household_id: UUID
    fooditem_id: UUID
    current_quantity: Decimal
    allocated_quantity: Decimal
    unit: str
    is_opened: bool
    food_state: FoodState
    is_leftover: bool
    storage_location: str | None
    # Made from other food at home, such as a curry from chicken and rice
    is_converted: bool
    # When it went into the freezer; null when not frozen
    frozen_at: datetime | None
    status: StorageStatus
    created_at: datetime
    updated_at: datetime

class FoodStorageDetailResponse(FoodStorageResponse):
    """ Response: Food storage with its food item name and category """

    name: str
    category: str | None

class UnplannedFoodStorageResponse(FoodStorageDetailResponse):
    """ Response: Food storage with remaining quantity """

    remaining_quantity: Decimal

class FoodStorageAvailabilityResponse(BaseModel):
    """ Response: Food availability information """

    storage_id: UUID
    household_id: UUID
    current_quantity: Decimal
    allocated_quantity: Decimal
    remaining_quantity: Decimal
    unit: str

class FoodShortage(BaseModel):
    """ Response: Reserved quantity that stock would no longer cover """

    current_quantity: Decimal
    allocated_quantity: Decimal
    shortage_quantity: Decimal
    unit: str

class FoodNeed(BaseModel):
    """ Response: Food to buy for planned meals, or because stock fell below its reservations """

    fooditem_id: UUID
    name: str
    quantity: Decimal
    unit: str
    meals: list[str]

class UsedUpFood(BaseModel):
    """ Response: Food used up recently that the household has none of now """

    fooditem_id: UUID
    name: str
    category: str | None
    unit: str
    # The amount the last record started with, to suggest buying the same again
    last_quantity: Decimal | None
    used_up_at: datetime

class FoodReservation(BaseModel):
    """ Response: A planned meal and how much of one food it keeps """

    meal_id: UUID
    date: date
    type: str
    description: str
    allocated_quantity: Decimal

class FoodStorageSummary(BaseModel):
    """ Response: Short summary of available food stock """

    storage_id: UUID
    name: str
    quantity: Decimal
    unit: str
    location: str | None
    is_opened: bool
    food_state: FoodState
    is_leftover: bool

# Update

class FoodStorageUpdate(BaseModel):
    """ Request: Update selected food storage fields """

    model_config = ConfigDict(extra = "forbid")

    current_quantity: Decimal | None = Field(
        default = None,
        ge = 0,
        max_digits = 12,
        decimal_places = 2,
        allow_inf_nan = False
    )

    is_opened: bool | None = None
    food_state: FoodState | None = None
    is_leftover: bool | None = None
    is_frozen: bool | None = None
    storage_location: StorageLocation | None = None

    @field_validator(
        "current_quantity",
        "is_opened",
        "food_state",
        "is_leftover",
        "is_frozen"
    )
    @classmethod
    def reject_explicit_null(cls, value):

        if value is None:
            raise ValueError("Field cannot be null")

        return value

    @model_validator(mode = "after")
    def require_update_field(self) -> Self:

        if not self.model_fields_set:
            raise ValueError("At least one field must be provided")

        return self

class FoodStorageConsume(BaseModel):
    """ Request: Record the quantity of food consumed """

    model_config = ConfigDict(extra = "forbid")

    quantity: Decimal = Field(
        gt = 0,
        max_digits = 12,
        decimal_places = 2,
        allow_inf_nan = False
    )

class FoodStorageDiscard(BaseModel):
    """ Request: Record the quantity of food discarded """

    model_config = ConfigDict(extra = "forbid")

    quantity: Decimal = Field(
        gt = 0,
        max_digits = 12,
        decimal_places = 2,
        allow_inf_nan = False
    )
