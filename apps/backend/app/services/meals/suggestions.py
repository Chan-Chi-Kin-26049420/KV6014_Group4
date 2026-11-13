from datetime import date
from uuid import UUID

from asyncpg import Record
from fastapi import HTTPException

from app.repositories.meals import recipes, suggestions as meal_suggestions
from app.services.households.access import HouseholdAccess
from app.services.meals import meals
from app.services.meals.history import create_meal_change

# Create

async def create_meal_suggestion(
    household: HouseholdAccess,
    *,
    meal_id: UUID,
    local_date: date,
    description: str,
    recipe_id: UUID | None
) -> Record:

    meals.validate_local_date(local_date)
    meal = await meals.get_meal_by_id(household, meal_id = meal_id)

    if not meals.is_upcoming_meal(meal, local_date):
        raise HTTPException(
            status_code = 422,
            detail = "Wishes can only be added to meals that are still to come"
        )

    if recipe_id is not None and await recipes.get_recipe_by_id(household.connection, household_id = household.household_id, recipe_id = recipe_id) is None:
        raise HTTPException(
            status_code = 404,
            detail = "Recipe not found"
        )

    async with household.connection.transaction():

        suggestion = await meal_suggestions.create_meal_suggestion(
            household.connection,
            household_id = household.household_id,
            meal_id = meal_id,
            user_id = household.user_id,
            description = description,
            recipe_id = recipe_id
        )

        await create_meal_change(
            household,
            meal_id = meal_id,
            change_type = "WISH_ADDED",
            details = {"suggestion_id": suggestion["suggestion_id"], "description": suggestion["description"]}
        )

        return suggestion

# Read

async def get_meal_suggestions_by_meal_id(household: HouseholdAccess, *, meal_id: UUID) -> list[Record]:

    await meals.get_meal_by_id(household, meal_id = meal_id)

    return await meal_suggestions.get_meal_suggestions_by_meal_id(
        household.connection,
        household_id = household.household_id,
        meal_id = meal_id
    )

# Update

async def decline_meal_suggestion(household: HouseholdAccess, *, meal_id: UUID, suggestion_id: UUID) -> None:

    async with household.connection.transaction():

        suggestion = await meal_suggestions.get_meal_suggestion_for_update(
            household.connection,
            household_id = household.household_id,
            suggestion_id = suggestion_id
        )

        if suggestion is None or suggestion["meal_id"] != meal_id:
            raise HTTPException(
                status_code = 404,
                detail = "Meal suggestion not found"
            )

        if suggestion["user_id"] != household.user_id and household.role != "OWNER":
            raise HTTPException(
                status_code = 403,
                detail = "Only the member who asked or the owner can decline this wish"
            )

        if suggestion["status"] != "OPEN":
            raise HTTPException(
                status_code = 409,
                detail = "This wish has already been answered"
            )

        await meal_suggestions.update_meal_suggestion_status(
            household.connection,
            household_id = household.household_id,
            suggestion_id = suggestion_id,
            status = "DECLINED"
        )

        await create_meal_change(
            household,
            meal_id = meal_id,
            change_type = "WISH_DECLINED",
            details = {"suggestion_id": suggestion_id, "description": suggestion["description"]}
        )

async def accept_meal_suggestion(household: HouseholdAccess, *, suggestion_id: UUID, meal_id: UUID, recipe_id: UUID) -> None:

    suggestion = await meal_suggestions.get_meal_suggestion_for_update(
        household.connection,
        household_id = household.household_id,
        suggestion_id = suggestion_id
    )

    if suggestion is None or suggestion["status"] != "OPEN":
        raise HTTPException(
            status_code = 409,
            detail = "This wish has already been answered"
        )

    if suggestion["meal_id"] != meal_id:
        raise HTTPException(
            status_code = 422,
            detail = "This wish is for a different meal"
        )

    await meal_suggestions.update_meal_suggestion_status(
        household.connection,
        household_id = household.household_id,
        suggestion_id = suggestion_id,
        status = "ACCEPTED",
        recipe_id = recipe_id
    )
