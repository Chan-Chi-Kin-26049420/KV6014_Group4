from typing import Annotated
from uuid import UUID

from asyncpg import Connection
from fastapi import APIRouter, Depends, status

from app.auth.backend import current_active_user
from app.db.dependencies import get_connection
from app.models.auth import User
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
    household_id: UUID,
    data: RecipeCreate,
    connection: Annotated[Connection, Depends(get_connection)],
    user: Annotated[User, Depends(current_active_user)]
):

    record = await meal_service.create_recipe(
        connection,
        household_id = household_id,
        user_id = user.user_id,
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
    household_id: UUID,
    connection: Annotated[Connection, Depends(get_connection)],
    user: Annotated[User, Depends(current_active_user)]
):

    records = await meal_service.get_recipes_by_household_id(
        connection,
        household_id = household_id,
        user_id = user.user_id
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
    household_id: UUID,
    recipe_id: UUID,
    connection: Annotated[Connection, Depends(get_connection)],
    user: Annotated[User, Depends(current_active_user)]
):

    record = await meal_service.get_recipe_by_id(
        connection,
        household_id = household_id,
        user_id = user.user_id,
        recipe_id = recipe_id
    )

    return RecipeResponse.model_validate(dict(record))
