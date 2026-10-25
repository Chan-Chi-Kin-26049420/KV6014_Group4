from uuid import UUID

from fastapi import APIRouter

from app.api.dependencies import CurrentHouseholdMember
from app.schemas.food.history import FoodHistoryResponse
from app.services.food import history as food_history_service

router = APIRouter()

# Read

@router.get(
    "/storage/{storage_id}/history",
    response_model = list[FoodHistoryResponse]
)
async def get_food_history_by_storage_id(
    household: CurrentHouseholdMember,
    storage_id: UUID,
):

    records = await food_history_service.get_food_history_by_storage_id(
        household,
        storage_id = storage_id
    )

    return [
        FoodHistoryResponse.model_validate(dict(record))
        for record in records
    ]
