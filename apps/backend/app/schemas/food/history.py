from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from app.schemas.food.types import FoodHistoryEventType

# Read

class FoodHistoryResponse(BaseModel):
    """ Response: A recorded change to food storage """

    history_id: UUID
    household_id: UUID
    storage_id: UUID
    event_type: FoodHistoryEventType
    change_type: str
    change_value: str | None
    user_id: UUID
    # Who made the change
    user_name: str | None
    shopping_item_id: UUID | None
    occurred_at: datetime
