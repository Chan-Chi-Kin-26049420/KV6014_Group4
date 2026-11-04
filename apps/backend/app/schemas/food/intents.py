from decimal import Decimal
from typing import Literal, Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.food.items import FoodItemCreate
from app.schemas.food.storage import (
    FoodStorageConsume,
    FoodStorageDetails,
    FoodStorageUpdate,
)
from app.schemas.food.types import FoodUnit

# Quantity

class FoodQuantity(BaseModel):

    model_config = ConfigDict(extra = "forbid")

    quantity_mode: Literal["amount", "fraction", "all"] = "amount"
    quantity: Decimal | None = Field(
        default = None,
        gt = 0,
        max_digits = 16,
        decimal_places = 6,
        allow_inf_nan = False
    )
    unit: FoodUnit | None = None

    @model_validator(mode = "after")
    def validate_quantity_mode(self) -> Self:

        if self.quantity_mode == "all":

            if self.quantity is not None or self.unit is not None:
                raise ValueError("All stock does not take a quantity or unit")

        elif self.quantity is None:
            raise ValueError("An amount or fraction requires a quantity")

        elif self.quantity_mode == "fraction" and (self.quantity > 1 or self.unit is not None):
            raise ValueError("A fraction must not exceed one or have a unit")

        return self

class FoodQuantityCalculation(BaseModel):
    """ Response: Stock quantity used to calculate a fraction or all """

    quantity_mode: Literal["fraction", "all"]
    fraction: Decimal
    base_quantity: Decimal
    unit: str

# Create

class FoodAdditionIntent(BaseModel):
    """ Intent: Add food with its item and storage details """

    model_config = ConfigDict(extra = "forbid")

    action: Literal["add_food"]
    item: FoodItemCreate
    storage: FoodStorageDetails

# Update

class FoodChangeIntent(BaseModel):
    """ Intent: Change selected fields of an existing food record """

    model_config = ConfigDict(extra = "forbid")

    action: Literal["update_food"]
    storage_id: UUID
    changes: FoodStorageUpdate

class FoodReductionIntent(FoodQuantity):
    """ Intent: Consume or discard an amount, a fraction or all stock """

    action: Literal["consume_food", "discard_food"]
    storage_id: UUID

class FoodReductionConfirmation(FoodStorageConsume):
    """ Request: Confirm consumption or disposal of an exact stored quantity """

    action: Literal["consume_food", "discard_food"]
    storage_id: UUID
