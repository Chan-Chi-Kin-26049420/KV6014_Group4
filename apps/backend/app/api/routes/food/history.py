from typing import Annotated
from uuid import UUID

from asyncpg import Connection
from fastapi import APIRouter, Depends

from app.auth.backend import current_active_user
from app.db.dependencies import get_connection
from app.models.auth import User
from app.schemas.food.history import FoodHistoryResponse
from app.services.food import history as food_history_service

router = APIRouter()

# Read

@router.get(
    "/storage/{storage_id}/history",
    response_model = list[FoodHistoryResponse]
)
async def get_food_history_by_storage_id(
    household_id: UUID,
    storage_id: UUID,
    connection: Annotated[Connection, Depends(get_connection)],
    user: Annotated[User, Depends(current_active_user)]
):

    records = await food_history_service.get_food_history_by_storage_id(
        connection,
        household_id = household_id,
        user_id = user.user_id,
        storage_id = storage_id
    )

    return [
        FoodHistoryResponse.model_validate(dict(record))
        for record in records
    ]
