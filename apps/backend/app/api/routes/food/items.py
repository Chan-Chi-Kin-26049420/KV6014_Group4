from fastapi import APIRouter, status

from app.api.dependencies import CurrentHouseholdMember
from app.schemas.food.items import FoodItemCreate, FoodItemResponse
from app.services.food import items as food_item_service

router = APIRouter()

# Create

@router.post(
    "/items",
    response_model = FoodItemResponse,
    status_code = status.HTTP_201_CREATED
)
async def create_food_item(
    household: CurrentHouseholdMember,
    data: FoodItemCreate,
):

    # An existing item with the same name is returned instead of a duplicate
    record = await food_item_service.get_or_create_food_item(
        household,
        name = data.name,
        category = data.category,
        default_unit = data.default_unit
    )

    return FoodItemResponse.model_validate(dict(record))

# Read

@router.get(
    "/items",
    response_model = list[FoodItemResponse]
)
async def get_visible_food_items_by_household_id(
    household: CurrentHouseholdMember,
):

    records = await food_item_service.get_visible_food_items_by_household_id(
        household
    )

    return [
        FoodItemResponse.model_validate(dict(record))
        for record in records
    ]
