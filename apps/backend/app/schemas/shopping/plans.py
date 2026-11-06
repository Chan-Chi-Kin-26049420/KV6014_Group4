from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator, model_validator

from app.schemas.food.types import FoodCategory, FoodName, FoodUnit

ShoppingPlanName = Annotated[
    str,
    StringConstraints(
        strip_whitespace = True,
        min_length = 1,
        max_length = 100
    )
]

ShoppingQuantity = Annotated[
    Decimal,
    Field(
        gt = 0,
        max_digits = 12,
        decimal_places = 2,
        allow_inf_nan = False
    )
]

ShoppingPlanStatus = Literal["OPEN", "COMPLETED"]

ShoppingItemStatus = Literal["PLANNED", "BOUGHT", "NOT_BOUGHT"]

# Create

class ShoppingPlanCreate(BaseModel):
    """ Request: Create a shopping plan, such as "Saturday big shop" """

    model_config = ConfigDict(extra = "forbid")

    name: ShoppingPlanName
    shop_date: date | None = None

class ShoppingItemCreate(BaseModel):
    """ Request: Add food to buy to a shopping plan; a new food name is added to the household's food """

    model_config = ConfigDict(extra = "forbid")

    name: FoodName
    category: FoodCategory | None = None
    quantity: ShoppingQuantity
    unit: FoodUnit

class ShoppingNeedsCreate(BaseModel):
    """ Request: Add the food planned meals still need to a shopping plan """

    model_config = ConfigDict(extra = "forbid")

    local_date: date

# Read

class ShoppingCheck(BaseModel):
    """
    Response: What the household has and needs of an item's food, in the item's unit.
    needed_quantity is what planned meals still need after their reservations and the free food at home.
    """

    needed_quantity: Decimal
    free_quantity: Decimal
    reserved_quantity: Decimal
    warning: Literal["ENOUGH_AT_HOME", "MORE_THAN_NEEDED"] | None

class ShoppingItemResponse(BaseModel):
    """ Response: Food on a shopping plan; planned_quantity is empty for food bought that was not on the plan """

    shopping_item_id: UUID
    plan_id: UUID
    fooditem_id: UUID
    name: str
    category: str | None
    planned_quantity: Decimal | None
    unit: str
    status: ShoppingItemStatus
    bought_quantity: Decimal | None
    bought_unit: str | None
    storage_id: UUID | None
    check: ShoppingCheck | None = None

class ShoppingPlanSummary(BaseModel):
    """ Response: A shopping plan with how many items it has and how many were bought """

    plan_id: UUID
    household_id: UUID
    name: str
    shop_date: date | None
    status: ShoppingPlanStatus
    created_by: UUID | None
    created_by_name: str | None
    completed_at: datetime | None
    item_count: int
    bought_count: int
    created_at: datetime
    updated_at: datetime

class ShoppingPlanResponse(ShoppingPlanSummary):
    """ Response: A shopping plan with its items """

    items: list[ShoppingItemResponse]

class ShoppingNeedsResponse(BaseModel):
    """ Response: How many foods were added from what planned meals need """

    added_count: int

# Update

class ShoppingPlanUpdate(BaseModel):
    """ Request: Rename a shopping plan or change its day; a null day clears it """

    model_config = ConfigDict(extra = "forbid")

    name: ShoppingPlanName | None = None
    shop_date: date | None = None

    @field_validator("name")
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

class ShoppingItemUpdate(BaseModel):
    """ Request: Change how much of a food to buy """

    model_config = ConfigDict(extra = "forbid")

    quantity: ShoppingQuantity
    unit: FoodUnit
