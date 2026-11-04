from datetime import date

from fastapi import APIRouter

from app.api.dependencies import CurrentHouseholdMember
from app.schemas.food.storage import FoodNeed
from app.services.food import needs as food_needs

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
