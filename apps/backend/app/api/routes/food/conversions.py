from uuid import UUID

from fastapi import APIRouter, status

from app.api.dependencies import CurrentHouseholdMember
from app.schemas.food.conversions import FoodConversionCreate, FoodConversionResponse, FoodConversionsResponse, FoodConversionUndoResponse
from app.services.food import conversions

router = APIRouter()

# Create

# Make a new food from food at home, such as a curry from chicken and rice
@router.post(
    "/conversions",
    response_model = FoodConversionResponse,
    status_code = status.HTTP_201_CREATED
)
async def create_food_conversion(
    household: CurrentHouseholdMember,
    data: FoodConversionCreate,
):

    return await conversions.create_food_conversion(household, data = data)

# Read

@router.get(
    "/storage/{storage_id}/conversions",
    response_model = FoodConversionsResponse
)
async def get_food_conversions_by_storage_id(
    household: CurrentHouseholdMember,
    storage_id: UUID,
):

    return await conversions.get_food_conversions_by_storage_id(household, storage_id = storage_id)

# Delete

# Undo making a food, before anything else changes
@router.delete(
    "/conversions/{storage_id}",
    response_model = FoodConversionUndoResponse
)
async def delete_food_conversion(
    household: CurrentHouseholdMember,
    storage_id: UUID,
):

    return await conversions.delete_food_conversion(household, storage_id = storage_id)
