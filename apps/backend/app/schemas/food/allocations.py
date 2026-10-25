from datetime import datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

# Create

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

# Read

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
