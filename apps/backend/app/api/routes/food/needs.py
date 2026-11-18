from datetime import date

from fastapi import APIRouter

from app.api.dependencies import CurrentHouseholdMember
from app.schemas.food.storage import FoodNeed, UsedUpFood
from app.services.food import needs as food_needs_service, storage as food_storage_service

router = APIRouter()

# Read

# Return food to be purchased
# Meal ingredient - reserved - free storage + Shortage
@router.get(
    "/needs",
    response_model = list[FoodNeed]
)
async def get_food_needs(
    household: CurrentHouseholdMember,
    local_date: date,
):

    return await food_needs_service.get_food_needs(
        household, 
        local_date = local_date
    )

# Return any food that has been used up and have none at home now
@router.get(
    "/used-up",
    response_model = list[UsedUpFood]
)
async def get_used_up_food(
    household: CurrentHouseholdMember,
):

    records = await food_storage_service.get_used_up_food_by_household_id(
        household
    )
    
    return [
        UsedUpFood.model_validate(dict(record)) 
        for record in records
    ]
