from decimal import Decimal
from typing import Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.food.types import FoodCategory, FoodName, FoodUnit
from app.schemas.shopping.plans import ShoppingPlanResponse, ShoppingQuantity
from app.schemas.updates.receipts import ReceiptItem

# Create

class ShoppingPurchase(BaseModel):
    """ Request: How much of a planned item was bought; 0 when it was not bought """

    model_config = ConfigDict(extra = "forbid")

    shopping_item_id: UUID
    quantity: Decimal = Field(
        ge = 0,
        max_digits = 12,
        decimal_places = 2,
        allow_inf_nan = False
    )

    # The planned unit when not given, such as 80 g bought for 1 bag planned
    unit: FoodUnit | None = None

class ShoppingExtraPurchase(BaseModel):
    """ Request: Food bought that was not on the plan """

    model_config = ConfigDict(extra = "forbid")

    name: FoodName
    category: FoodCategory | None = None
    quantity: ShoppingQuantity
    unit: FoodUnit

class ShoppingPurchases(BaseModel):
    """ Request: What was actually bought; every planned item is answered once """

    model_config = ConfigDict(extra = "forbid")

    items: list[ShoppingPurchase] = Field(default_factory = list, max_length = 100)
    extras: list[ShoppingExtraPurchase] = Field(default_factory = list, max_length = 50)

    @model_validator(mode = "after")
    def reject_repeated_items(self) -> Self:

        ids = [item.shopping_item_id for item in self.items]

        if len(ids) != len(set(ids)):
            raise ValueError("Each item can only be answered once")

        return self

class ShoppingReceiptMatch(BaseModel):
    """ A planned item AI Helper found on the receipt, by its number in the list it was given """

    model_config = ConfigDict(extra = "forbid", str_strip_whitespace = True)

    item: int = Field(ge = 1)
    quantity: Decimal = Field(gt = 0, le = 100000, max_digits = 12, decimal_places = 3)
    unit: str = Field(min_length = 1, max_length = 20)

class ShoppingReceiptScan(BaseModel):
    """ AI Helper's matching of a receipt to a plan; also the JSON it is asked to return """

    model_config = ConfigDict(extra = "forbid")

    is_receipt: bool
    matches: list[ShoppingReceiptMatch] = Field(default_factory = list, max_length = 100)
    extras: list[ReceiptItem] = Field(default_factory = list, max_length = 20)

# Read

class ShoppingPurchasesResponse(BaseModel):
    """ Response: The completed plan and how many foods were added to the kitchen """

    plan: ShoppingPlanResponse
    added_count: int

class ShoppingReceiptItem(BaseModel):
    """ Response: How much of a planned item the receipt shows """

    shopping_item_id: UUID
    quantity: Decimal
    unit: str

class ShoppingReceiptResponse(BaseModel):
    """ Response: The receipt read against the plan, for the member to check before recording it """

    matches: list[ShoppingReceiptItem]
    extras: list[ReceiptItem]
