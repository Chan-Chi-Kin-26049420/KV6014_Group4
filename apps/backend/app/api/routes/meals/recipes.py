from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, status

from app.api.dependencies import CurrentHouseholdMember
from app.integrations.dependencies import get_qwen_client
from app.integrations.qwen import QwenClient
from app.schemas.meals.recipes import (
    RecipeCreate,
    RecipeDetailResponse,
    RecipeIdeaRequest,
    RecipeMatchResponse,
    RecipeResponse,
)
from app.services.meals import recipe_ideas, recipe_matching, recipes as meal_service

router = APIRouter(
    prefix = "/households/{household_id}/recipes",
    tags = ["Recipes"]
)

# Recipe: Create

@router.post(
    "",
    response_model = RecipeDetailResponse,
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
        source_type = data.source_type,
        ingredients = [ingredient.model_dump() for ingredient in data.ingredients]
    )

    ingredients = await meal_service.get_recipe_ingredients(household, recipe_id = record["recipe_id"])

    return RecipeDetailResponse.model_validate({**dict(record), "ingredients": [dict(ingredient) for ingredient in ingredients]})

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

# The household's recipes that the food at home can make, closest first
@router.get(
    "/matches",
    response_model = list[RecipeMatchResponse]
)
async def get_recipe_matches(
    household: CurrentHouseholdMember,
):

    return await recipe_matching.get_recipe_matches(household)

# AI Helper's recipe ideas; nothing is saved. A POST because it takes a body and calls Qwen, so each answer differs
@router.post(
    "/ideas",
    response_model = list[RecipeMatchResponse]
)
async def suggest_recipe_ideas(
    household: CurrentHouseholdMember,
    data: RecipeIdeaRequest,
    qwen_client: Annotated[QwenClient, Depends(get_qwen_client)]
):

    return await recipe_ideas.suggest_recipe_ideas(
        household,
        local_date = data.local_date,
        meal_id = data.meal_id,
        goal = data.goal,
        request = data.request,
        exclude = data.exclude,
        qwen_client = qwen_client
    )

@router.get(
    "/{recipe_id}",
    response_model = RecipeDetailResponse
)
async def get_recipe_by_id(
    household: CurrentHouseholdMember,
    recipe_id: UUID,
):

    record = await meal_service.get_recipe_by_id(
        household,
        recipe_id = recipe_id
    )

    ingredients = await meal_service.get_recipe_ingredients(household, recipe_id = recipe_id)

    return RecipeDetailResponse.model_validate({**dict(record), "ingredients": [dict(ingredient) for ingredient in ingredients]})
