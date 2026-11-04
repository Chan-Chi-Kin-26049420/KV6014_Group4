from uuid import UUID

from fastapi import APIRouter, status

from app.api.dependencies import CurrentHouseholdMember
from app.schemas.meals.meals import MealCompletion, MealCreateRequest, MealResponse
from app.schemas.meals.recipes import MealFromRecipe, MealPlanResponse, MealRecipeChoice
from app.services.meals import meals as meal_service, planning

router = APIRouter()

# Create

@router.post(
    "",
    response_model = MealResponse,
    status_code = status.HTTP_201_CREATED
)
async def create_meal(
    household: CurrentHouseholdMember,
    data: MealCreateRequest,
):

    meal_service.validate_local_date(data.local_date)
    meal_service.validate_meal_date(data.meal_date, data.local_date)

    record = await meal_service.create_meal(
        household,
        meal_date = data.meal_date,
        meal_type = data.meal_type,
        description = data.description,
        recipe_id = data.recipe_id,
        remarks = data.remarks
    )

    return MealResponse.model_validate(dict(record))

@router.post(
    "/from-recipe",
    response_model = MealPlanResponse,
    status_code = status.HTTP_201_CREATED
)
async def plan_meal_from_recipe(
    household: CurrentHouseholdMember,
    data: MealFromRecipe,
):

    return await planning.plan_meal_from_recipe(household, data = data)

# Read

@router.get(
    "",
    response_model = list[MealResponse]
)
async def get_meals_by_household_id(
    household: CurrentHouseholdMember,
):

    records = await meal_service.get_meals_by_household_id(
        household
    )

    return [
        MealResponse.model_validate(dict(record))
        for record in records
    ]

@router.get(
    "/{meal_id}",
    response_model = MealResponse
)
async def get_meal_by_id(
    household: CurrentHouseholdMember,
    meal_id: UUID,
):

    record = await meal_service.get_meal_by_id(
        household,
        meal_id = meal_id
    )

    return MealResponse.model_validate(dict(record))

# Update

@router.post(
    "/{meal_id}/recipe",
    response_model = MealPlanResponse
)
async def choose_meal_recipe(
    household: CurrentHouseholdMember,
    meal_id: UUID,
    data: MealRecipeChoice,
):

    return await planning.choose_meal_recipe(household, meal_id = meal_id, data = data)

@router.post(
    "/{meal_id}/complete",
    response_model = MealResponse
)
async def complete_meal(
    household: CurrentHouseholdMember,
    meal_id: UUID,
    data: MealCompletion,
):

    meal_service.validate_local_date(data.local_date)

    record = await meal_service.complete_meal(
        household,
        meal_id = meal_id,
        local_date = data.local_date,
        used = {use.allocation_id: use.quantity for use in data.used}
    )

    return MealResponse.model_validate(dict(record))
