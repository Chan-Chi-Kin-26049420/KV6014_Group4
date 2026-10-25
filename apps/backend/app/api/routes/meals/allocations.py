from uuid import UUID

from fastapi import APIRouter, status

from app.api.dependencies import CurrentHouseholdMember
from app.schemas.food.allocations import FoodAllocationCreate, FoodAllocationResponse
from app.services.food import allocations as food_service

router = APIRouter()

# Create

@router.post(
    "/{meal_id}/allocations",
    response_model = FoodAllocationResponse,
    status_code = status.HTTP_201_CREATED
)
async def create_food_allocation(
    household: CurrentHouseholdMember,
    meal_id: UUID,
    data: FoodAllocationCreate,
):

    record = await food_service.create_food_allocation(
        household,
        meal_id = meal_id,
        storage_id = data.storage_id,
        allocated_quantity = data.allocated_quantity
    )

    return FoodAllocationResponse.model_validate(dict(record))

# Read

@router.get(
    "/{meal_id}/allocations",
    response_model = list[FoodAllocationResponse]
)
async def get_active_food_allocations_by_meal_id(
    household: CurrentHouseholdMember,
    meal_id: UUID,
):

    records = await food_service.get_active_food_allocations_by_meal_id(
        household,
        meal_id = meal_id
    )

    return [
        FoodAllocationResponse.model_validate(dict(record))
        for record in records
    ]
