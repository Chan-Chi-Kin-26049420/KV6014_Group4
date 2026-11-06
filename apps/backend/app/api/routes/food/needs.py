from datetime import date

from fastapi import APIRouter

from app.api.dependencies import CurrentHouseholdMember
from app.schemas.food.storage import FoodNeed, UsedUpFood
from app.services.food import needs as food_needs, storage as food_storage

router = APIRouter()

# Read

# What to buy for planned meals and for stock below its reservations
@router.get(
    "/needs",
    response_model = list[FoodNeed]
)
async def get_food_needs(
    household: CurrentHouseholdMember,
    local_date: date,
):

    return await food_needs.get_food_needs(household, local_date = local_date)

# Food used up recently that the household has none of now, to buy again
@router.get(
    "/used-up",
    response_model = list[UsedUpFood]
)
async def get_used_up_food(
    household: CurrentHouseholdMember,
):

    records = await food_storage.get_used_up_food_by_household_id(household)
    return [UsedUpFood.model_validate(dict(record)) for record in records]
