from uuid import UUID

from fastapi import APIRouter, status

from app.api.dependencies import CurrentHouseholdMember
from app.schemas.food.allocations import FoodAllocationCreate, FoodAllocationResponse
from app.schemas.meals.changes import AffectedFood, FoodAllocationsUpdate
from app.services.food import allocations as food_service
from app.services.meals import changes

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

# Update

@router.patch(
    "/{meal_id}/allocations",
    response_model = list[AffectedFood]
)
async def update_food_allocations(
    household: CurrentHouseholdMember,
    meal_id: UUID,
    data: FoodAllocationsUpdate,
):

    return await changes.update_food_allocations(
        household,
        meal_id = meal_id,
        amounts = {allocation.storage_id: allocation.allocated_quantity for allocation in data.allocations}
    )
