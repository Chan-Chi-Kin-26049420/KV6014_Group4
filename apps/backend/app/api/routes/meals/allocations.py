from uuid import UUID

from fastapi import APIRouter

from app.api.dependencies import CurrentHouseholdMember
from app.schemas.food.allocations import FoodAllocationResponse
from app.schemas.meals.changes import AffectedFood, FoodAllocationsUpdate
from app.services.food import allocations as food_allocation_service
from app.services.meals import changes as meal_changes_service

router = APIRouter()

# Read

@router.get(
    "/{meal_id}/allocations",
    response_model = list[FoodAllocationResponse]
)
async def get_active_food_allocations_by_meal_id(
    household: CurrentHouseholdMember,
    meal_id: UUID,
):

    records = await food_allocation_service.get_active_food_allocations_by_meal_id(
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

    return await meal_changes_service.update_food_allocations(
        household,
        meal_id = meal_id,
        amounts = {allocation.storage_id: allocation.allocated_quantity for allocation in data.allocations}
    )
