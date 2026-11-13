from uuid import UUID

from fastapi import APIRouter, status

from app.api.dependencies import CurrentHouseholdMember
from app.schemas.meals.changes import MealCancelResponse, MealChangeResponse, MealUpdate
from app.schemas.meals.meals import MealCompletion, MealCreateRequest, MealListResponse, MealResponse
from app.schemas.meals.recipes import MealFromRecipe, MealPlanResponse, MealRecipeChoice
from app.services.meals import changes as meal_change_service, meals as meal_service, planning as meal_planning_service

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

    return await meal_planning_service.plan_meal_from_recipe(
        household, 
        data = data
    )

# Read

@router.get(
    "",
    response_model = list[MealListResponse]
)
async def get_meals_by_household_id(
    household: CurrentHouseholdMember,
):

    records = await meal_service.get_meals_by_household_id(
        household
    )

    return [
        MealListResponse.model_validate(dict(record))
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

@router.get(
    "/{meal_id}/changes",
    response_model = list[MealChangeResponse]
)
async def get_meal_changes_by_meal_id(
    household: CurrentHouseholdMember,
    meal_id: UUID,
):

    records = await meal_change_service.get_meal_changes_by_meal_id(
        household,
        meal_id = meal_id
    )

    return [
        MealChangeResponse.model_validate(record)
        for record in records
    ]

# Update

@router.patch(
    "/{meal_id}",
    response_model = MealResponse
)
async def update_meal(
    household: CurrentHouseholdMember,
    meal_id: UUID,
    data: MealUpdate,
):

    record = await meal_change_service.update_meal(
        household,
        meal_id = meal_id,
        local_date = data.local_date,
        fields = data.model_dump(include = data.model_fields_set - {"local_date"})
    )

    return MealResponse.model_validate(dict(record))

@router.post(
    "/{meal_id}/cancel",
    response_model = MealCancelResponse
)
async def cancel_meal(
    household: CurrentHouseholdMember,
    meal_id: UUID,
):

    result = await meal_change_service.cancel_meal(
        household,
        meal_id = meal_id
    )

    return MealCancelResponse.model_validate({**result, "meal": dict(result["meal"])})

@router.post(
    "/{meal_id}/recipe",
    response_model = MealPlanResponse
)
async def choose_meal_recipe(
    household: CurrentHouseholdMember,
    meal_id: UUID,
    data: MealRecipeChoice,
):

    return await meal_planning_service.choose_meal_recipe(
        household, 
        meal_id = meal_id, 
        data = data
    )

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
