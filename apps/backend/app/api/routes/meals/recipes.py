from uuid import UUID

from fastapi import APIRouter, status

from app.api.dependencies import CurrentHouseholdMember
from app.schemas.meals.recipes import RecipeCreate, RecipeResponse
from app.services.meals import recipes as meal_service

router = APIRouter(
    prefix = "/households/{household_id}/recipes",
    tags = ["Recipes"]
)

# Recipe: Create

@router.post(
    "",
    response_model = RecipeResponse,
    status_code = status.HTTP_201_CREATED
)
async def create_recipe(
    household: CurrentHouseholdMember,
    data: RecipeCreate,
):

    record = await meal_service.create_recipe(
        household,
        name = data.name,
        instructions = data.instructions,
        servings = data.servings,
        source_type = data.source_type
    )

    return RecipeResponse.model_validate(dict(record))

# Recipe: Read

@router.get(
    "",
    response_model = list[RecipeResponse]
)
async def get_recipes_by_household_id(
    household: CurrentHouseholdMember,
):

    records = await meal_service.get_recipes_by_household_id(
        household
    )

    return [
        RecipeResponse.model_validate(dict(record))
        for record in records
    ]

@router.get(
    "/{recipe_id}",
    response_model = RecipeResponse
)
async def get_recipe_by_id(
    household: CurrentHouseholdMember,
    recipe_id: UUID,
):

    record = await meal_service.get_recipe_by_id(
        household,
        recipe_id = recipe_id
    )

    return RecipeResponse.model_validate(dict(record))
