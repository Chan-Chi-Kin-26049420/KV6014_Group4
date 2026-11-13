from uuid import UUID

from fastapi import APIRouter, status

from app.api.dependencies import CurrentHouseholdMember
from app.schemas.meals.suggestions import MealSuggestionCreate, MealSuggestionResponse
from app.services.meals import suggestions as suggestion_service

router = APIRouter()

# Create

@router.post(
    "/{meal_id}/suggestions",
    response_model = MealSuggestionResponse,
    status_code = status.HTTP_201_CREATED
)
async def create_meal_suggestion(
    household: CurrentHouseholdMember,
    meal_id: UUID,
    data: MealSuggestionCreate,
):

    record = await suggestion_service.create_meal_suggestion(
        household,
        meal_id = meal_id,
        local_date = data.local_date,
        description = data.description,
        recipe_id = data.recipe_id
    )

    return MealSuggestionResponse.model_validate(dict(record))

# Read

@router.get(
    "/{meal_id}/suggestions",
    response_model = list[MealSuggestionResponse]
)
async def get_meal_suggestions_by_meal_id(
    household: CurrentHouseholdMember,
    meal_id: UUID,
):

    records = await suggestion_service.get_meal_suggestions_by_meal_id(
        household, 
        meal_id = meal_id
    )
    
    return [
        MealSuggestionResponse.model_validate(dict(record)) 
        for record in records
    ]

# Update

@router.post(
    "/{meal_id}/suggestions/{suggestion_id}/decline",
    status_code = status.HTTP_204_NO_CONTENT
)
async def decline_meal_suggestion(
    household: CurrentHouseholdMember,
    meal_id: UUID,
    suggestion_id: UUID,
):

    await suggestion_service.decline_meal_suggestion(
        household, 
        meal_id = meal_id, 
        suggestion_id = suggestion_id
    )
