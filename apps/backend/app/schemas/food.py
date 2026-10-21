from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator
)

FoodName = Annotated[
    str,
    StringConstraints(
        strip_whitespace = True,
        min_length = 1,
        max_length = 100
    )
]

FoodCategory = Annotated[
    str,
    StringConstraints(
        strip_whitespace = True,
        min_length = 1,
        max_length = 50
    )
]

FoodUnit = Annotated[
    str,
    StringConstraints(
        strip_whitespace = True,
        min_length = 1,
        max_length = 20
    )
]

StorageLocation = Annotated[
    str,
    StringConstraints(
        strip_whitespace = True,
        min_length = 1,
        max_length = 100
    )
]

FoodState = Literal["RAW", "COOKED"]
StorageStatus = Literal["AVAILABLE", "CONSUMED", "DISCARDED"]

FoodHistoryEventType = Literal[
    "CREATED",
    "UPDATED",
    "CONSUMED",
    "DISCARDED"
]

# Food items

class FoodItemCreate(BaseModel):
    """ Request: Create a household-specific food item """

    model_config = ConfigDict(extra = "forbid")

    name: FoodName
    category: FoodCategory | None = None
    default_unit: FoodUnit

class FoodItemResponse(BaseModel):
    """ Response: Food item information """

    fooditem_id: UUID
    scope_household_id: UUID | None
    name: str
    category: str | None
    default_unit: str
    created_at: datetime
    updated_at: datetime

# Food storage

class FoodStorageCreate(BaseModel):
    """ Request: Create a food storage record """

    model_config = ConfigDict(extra = "forbid")

    fooditem_id: UUID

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
    storage_location: StorageLocation | None = None

    @field_validator(
        "current_quantity",
        "is_opened",
        "food_state",
        "is_leftover"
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
    status: StorageStatus
    created_at: datetime
    updated_at: datetime
    
class UnplannedFoodStorageResponse(FoodStorageResponse):
    """ Response: Food storage with remaining quantity """

    remaining_quantity: Decimal
    
class FoodAllocationCreate(BaseModel):
    """ Request: Create food allocation record """

    model_config = ConfigDict(extra = "forbid")

    storage_id: UUID

    allocated_quantity: Decimal = Field(
        gt = 0,
        max_digits = 12,
        decimal_places = 2,
        allow_inf_nan = False
    )

class FoodAllocationResponse(BaseModel):
    """ Response: Food allocation information """

    allocation_id: UUID
    household_id: UUID
    storage_id: UUID
    meal_id: UUID
    allocated_quantity: Decimal
    status: Literal["ACTIVE", "RELEASED", "CONSUMED"]
    created_at: datetime
    updated_at: datetime
    
class FoodStorageAvailabilityResponse(BaseModel):
    """ Response: Food availability information """

    storage_id: UUID
    household_id: UUID
    current_quantity: Decimal
    allocated_quantity: Decimal
    remaining_quantity: Decimal
    unit: str
    
# Food consumption and disposal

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
    
# Food history

class FoodHistoryResponse(BaseModel):
    """ Response: A recorded change to food storage """

    history_id: UUID
    household_id: UUID
    storage_id: UUID
    event_type: FoodHistoryEventType
    change_type: str
    change_value: str | None
    user_id: UUID
    shopping_item_id: UUID | None
    occurred_at: datetime