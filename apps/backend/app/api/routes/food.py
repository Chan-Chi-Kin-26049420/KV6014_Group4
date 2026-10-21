from typing import Annotated
from uuid import UUID

from asyncpg import Connection
from fastapi import APIRouter, Depends, status

from app.auth.backend import current_active_user
from app.db.dependencies import get_connection
from app.models.auth import User
from app.schemas.food import (
    FoodItemCreate,
    FoodItemResponse,
    FoodStorageAvailabilityResponse,
    FoodStorageCreate,
    FoodStorageUpdate,
    FoodStorageResponse,
    FoodHistoryResponse,
    FoodStorageConsume,
    FoodStorageDiscard,
    UnplannedFoodStorageResponse
)
from app.services import food as food_service

router = APIRouter(
    prefix = "/households/{household_id}/food",
    tags = ["Food"]
)

# Food items

@router.post(
    "/items",
    response_model = FoodItemResponse,
    status_code = status.HTTP_201_CREATED
)
async def create_food_item(
    household_id: UUID,
    data: FoodItemCreate,
    connection: Annotated[Connection, Depends(get_connection)],
    user: Annotated[User, Depends(current_active_user)]
):

    record = await food_service.create_food_item(
        connection,
        household_id = household_id,
        user_id = user.user_id,
        name = data.name,
        category = data.category,
        default_unit = data.default_unit
    )

    return FoodItemResponse.model_validate(dict(record))

@router.get(
    "/items",
    response_model = list[FoodItemResponse]
)
async def get_visible_food_items_by_household_id(
    household_id: UUID,
    connection: Annotated[Connection, Depends(get_connection)],
    user: Annotated[User, Depends(current_active_user)]
):

    records = await food_service.get_visible_food_items_by_household_id(
        connection,
        household_id = household_id,
        user_id = user.user_id
    )

    return [
        FoodItemResponse.model_validate(dict(record))
        for record in records
    ]

# Food storage

@router.post(
    "/storage",
    response_model = FoodStorageResponse,
    status_code = status.HTTP_201_CREATED
)
async def create_food_storage(
    household_id: UUID,
    data: FoodStorageCreate,
    connection: Annotated[Connection, Depends(get_connection)],
    user: Annotated[User, Depends(current_active_user)]
):

    record = await food_service.create_food_storage(
        connection,
        household_id = household_id,
        user_id = user.user_id,
        fooditem_id = data.fooditem_id,
        current_quantity = data.current_quantity,
        unit = data.unit,
        is_opened = data.is_opened,
        food_state = data.food_state,
        is_leftover = data.is_leftover,
        storage_location = data.storage_location
    )

    return FoodStorageResponse.model_validate(dict(record))

@router.get(
    "/storage",
    response_model = list[FoodStorageResponse]
)
async def get_available_food_storage_by_household_id(
    household_id: UUID,
    connection: Annotated[Connection, Depends(get_connection)],
    user: Annotated[User, Depends(current_active_user)]
):

    records = await food_service.get_available_food_storage_by_household_id(
        connection,
        household_id = household_id,
        user_id = user.user_id
    )

    return [
        FoodStorageResponse.model_validate(dict(record))
        for record in records
    ]
    
@router.get(
    "/storage/unplanned",
    response_model = list[UnplannedFoodStorageResponse]
)
async def get_unplanned_food_storage_by_household_id(
    household_id: UUID,
    connection: Annotated[Connection, Depends(get_connection)],
    user: Annotated[User, Depends(current_active_user)]
):

    records = await food_service.get_unplanned_food_storage_by_household_id(
        connection,
        household_id = household_id,
        user_id = user.user_id
    )

    return [
        UnplannedFoodStorageResponse.model_validate(dict(record))
        for record in records
    ]

@router.get(
    "/storage/{storage_id}",
    response_model = FoodStorageResponse
)
async def get_food_storage_by_id(
    household_id: UUID,
    storage_id: UUID,
    connection: Annotated[Connection, Depends(get_connection)],
    user: Annotated[User, Depends(current_active_user)]
):

    record = await food_service.get_food_storage_by_id(
        connection,
        household_id = household_id,
        user_id = user.user_id,
        storage_id = storage_id
    )

    return FoodStorageResponse.model_validate(dict(record))

@router.get(
    "/storage/{storage_id}/availability",
    response_model = FoodStorageAvailabilityResponse
)
async def get_food_storage_availability_by_id(
    household_id: UUID,
    storage_id: UUID,
    connection: Annotated[Connection, Depends(get_connection)],
    user: Annotated[User, Depends(current_active_user)]
):

    record = await food_service.get_food_storage_availability_by_id(
        connection,
        household_id = household_id,
        user_id = user.user_id,
        storage_id = storage_id
    )

    return FoodStorageAvailabilityResponse.model_validate(dict(record))

@router.patch(
    "/storage/{storage_id}",
    response_model = FoodStorageResponse
)
async def update_food_storage(
    household_id: UUID,
    storage_id: UUID,
    data: FoodStorageUpdate,
    connection: Annotated[Connection, Depends(get_connection)],
    user: Annotated[User, Depends(current_active_user)]
):

    record = await food_service.update_food_storage(
        connection,
        household_id = household_id,
        user_id = user.user_id,
        storage_id = storage_id,
        changes = data.model_dump(exclude_unset = True)
    )

    return FoodStorageResponse.model_validate(dict(record))

# Food consumption and disposal

@router.post(
    "/storage/{storage_id}/consume",
    response_model = FoodStorageResponse
)
async def consume_food_storage(
    household_id: UUID,
    storage_id: UUID,
    data: FoodStorageConsume,
    connection: Annotated[Connection, Depends(get_connection)],
    user: Annotated[User, Depends(current_active_user)]
):

    record = await food_service.decrease_food_storage_quantity(
        connection,
        household_id = household_id,
        user_id = user.user_id,
        storage_id = storage_id,
        quantity = data.quantity,
        event_type = "CONSUMED"
    )

    return FoodStorageResponse.model_validate(dict(record))

@router.post(
    "/storage/{storage_id}/discard",
    response_model = FoodStorageResponse
)
async def discard_food_storage(
    household_id: UUID,
    storage_id: UUID,
    data: FoodStorageDiscard,
    connection: Annotated[Connection, Depends(get_connection)],
    user: Annotated[User, Depends(current_active_user)]
):

    record = await food_service.decrease_food_storage_quantity(
        connection,
        household_id = household_id,
        user_id = user.user_id,
        storage_id = storage_id,
        quantity = data.quantity,
        event_type = "DISCARDED"
    )

    return FoodStorageResponse.model_validate(dict(record))

# Food history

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

    records = await food_service.get_food_history_by_storage_id(
        connection,
        household_id = household_id,
        user_id = user.user_id,
        storage_id = storage_id
    )

    return [
        FoodHistoryResponse.model_validate(dict(record))
        for record in records
    ]
