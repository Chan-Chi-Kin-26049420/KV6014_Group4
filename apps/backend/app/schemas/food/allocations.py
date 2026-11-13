from datetime import datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel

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
