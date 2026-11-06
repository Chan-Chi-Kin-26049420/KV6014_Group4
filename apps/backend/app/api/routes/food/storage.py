from uuid import UUID

from fastapi import APIRouter, status

from app.api.dependencies import CurrentHouseholdMember
from app.schemas.food.storage import (
    FoodStorageAvailabilityResponse,
    FoodStorageCreate,
    FoodStorageDetailResponse,
    FoodStorageUpdate,
    FoodStorageResponse,
    FoodStorageConsume,
    FoodStorageDiscard,
    FoodReservation,
    UnplannedFoodStorageResponse,
)
from app.services.food import allocations as food_allocation_service, storage as food_storage_service

router = APIRouter()

# Create

@router.post(
    "/storage",
    response_model = FoodStorageResponse,
    status_code = status.HTTP_201_CREATED
)
async def create_food_storage(
    household: CurrentHouseholdMember,
    data: FoodStorageCreate,
):

    record = await food_storage_service.create_food_storage(
        household,
        fooditem_id = data.fooditem_id,
        current_quantity = data.current_quantity,
        unit = data.unit,
        is_opened = data.is_opened,
        food_state = data.food_state,
        is_leftover = data.is_leftover,
        storage_location = data.storage_location
    )

    return FoodStorageResponse.model_validate(dict(record))

# Read

@router.get(
    "/storage",
    response_model = list[FoodStorageDetailResponse]
)
async def get_available_food_storage_by_household_id(
    household: CurrentHouseholdMember,
):

    records = await food_storage_service.get_available_food_storage_by_household_id(
        household
    )

    return [
        FoodStorageDetailResponse.model_validate(dict(record))
        for record in records
    ]

@router.get(
    "/storage/unplanned",
    response_model = list[UnplannedFoodStorageResponse]
)
async def get_unplanned_food_storage_by_household_id(
    household: CurrentHouseholdMember,
):

    records = await food_storage_service.get_unplanned_food_storage_by_household_id(
        household
    )

    return [
        UnplannedFoodStorageResponse.model_validate(dict(record))
        for record in records
    ]

@router.get(
    "/storage/{storage_id}",
    response_model = FoodStorageDetailResponse,
    operation_id = "get_food_storage_by_id_households__household_id__food_storage__storage_id__get"
)
async def get_food_storage_by_storage_id(
    household: CurrentHouseholdMember,
    storage_id: UUID,
):

    record = await food_storage_service.get_food_storage_by_storage_id(
        household,
        storage_id = storage_id
    )

    return FoodStorageDetailResponse.model_validate(dict(record))

@router.get(
    "/storage/{storage_id}/availability",
    response_model = FoodStorageAvailabilityResponse,
    operation_id = "get_food_storage_availability_by_id_households__household_id__food_storage__storage_id__availability_get"
)
async def get_food_storage_availability_by_storage_id(
    household: CurrentHouseholdMember,
    storage_id: UUID,
):

    record = await food_storage_service.get_food_storage_availability_by_storage_id(
        household,
        storage_id = storage_id
    )

    return FoodStorageAvailabilityResponse.model_validate(dict(record))

@router.get(
    "/storage/{storage_id}/reservations",
    response_model = list[FoodReservation]
)
async def get_food_reservations_by_storage_id(
    household: CurrentHouseholdMember,
    storage_id: UUID,
):

    return await food_allocation_service.get_food_reservations_by_storage_id(household, storage_id = storage_id)

# Update

@router.patch(
    "/storage/{storage_id}",
    response_model = FoodStorageResponse
)
async def update_food_storage(
    household: CurrentHouseholdMember,
    storage_id: UUID,
    data: FoodStorageUpdate,
):

    record = await food_storage_service.update_food_storage(
        household,
        storage_id = storage_id,
        changes = data.model_dump(exclude_unset = True)
    )

    return FoodStorageResponse.model_validate(dict(record))

@router.post(
    "/storage/{storage_id}/consume",
    response_model = FoodStorageResponse
)
async def consume_food_storage(
    household: CurrentHouseholdMember,
    storage_id: UUID,
    data: FoodStorageConsume,
):

    record = await food_storage_service.decrease_food_storage_quantity(
        household,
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
    household: CurrentHouseholdMember,
    storage_id: UUID,
    data: FoodStorageDiscard,
):

    record = await food_storage_service.decrease_food_storage_quantity(
        household,
        storage_id = storage_id,
        quantity = data.quantity,
        event_type = "DISCARDED"
    )

    return FoodStorageResponse.model_validate(dict(record))
