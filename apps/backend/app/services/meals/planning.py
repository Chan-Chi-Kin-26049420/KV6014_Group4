from decimal import Decimal
from uuid import UUID

from fastapi import HTTPException

from app.repositories.food import allocations as food_allocation_repository
from app.repositories.meals import meals as meal_repository
from app.schemas.meals.recipes import MealFromRecipe, MealRecipeChoice
from app.services.food import allocations as food_allocations, storage as food_storage
from app.services.food.units import convert_quantity
from app.services.households.access import HouseholdAccess
from app.services.meals import changes, meals, recipes, suggestions
from app.services.meals.recipe_matching import match_ingredients

# Create

async def plan_meal_from_recipe(household: HouseholdAccess, *, data: MealFromRecipe) -> dict:

    meals.validate_local_date(data.local_date)
    meals.validate_meal_date(data.meal_date, data.local_date)

    async with household.connection.transaction():

        recipe = await recipes.get_recipe_by_id(household, recipe_id = data.recipe_id)

        meal = await meals.create_meal(
            household,
            meal_date = data.meal_date,
            meal_type = data.meal_type,
            description = recipe["name"],
            recipe_id = recipe["recipe_id"]
        )

        return await reserve_recipe_food(household, meal_id = meal["meal_id"], recipe_id = recipe["recipe_id"])

# Update

async def choose_meal_recipe(household: HouseholdAccess, *, meal_id: UUID, data: MealRecipeChoice) -> dict:

    meals.validate_local_date(data.local_date)

    async with household.connection.transaction():

        meal = await meal_repository.get_meal_by_id_for_update(
            household.connection,
            household_id = household.household_id,
            meal_id = meal_id
        )

        if meal is None:
            raise HTTPException(
                status_code = 404,
                detail = "Meal not found"
            )

        if not meals.is_upcoming_meal(meal, data.local_date):
            raise HTTPException(
                status_code = 409,
                detail = "Only a meal that is still to come can change its recipe"
            )

        if data.recipe is not None:
            recipe = await recipes.create_recipe(household, **data.recipe.model_dump())
        else:
            recipe = await recipes.get_recipe_by_id(household, recipe_id = data.recipe_id)

        await meal_repository.update_meal_recipe(
            household.connection,
            household_id = household.household_id,
            meal_id = meal_id,
            recipe_id = recipe["recipe_id"]
        )

        await changes.create_meal_change(
            household,
            meal_id = meal_id,
            change_type = "RECIPE_CHOSEN",
            details = {"recipe_id": recipe["recipe_id"], "name": recipe["name"]}
        )

        for suggestion_id in sorted(set(data.suggestion_ids), key = str):
            await suggestions.accept_meal_suggestion(
                household,
                suggestion_id = suggestion_id,
                meal_id = meal_id,
                recipe_id = recipe["recipe_id"]
            )

        await release_food_not_in_recipe(household, meal_id = meal_id, recipe_id = recipe["recipe_id"])

        return await reserve_recipe_food(household, meal_id = meal_id, recipe_id = recipe["recipe_id"])

async def release_food_not_in_recipe(household: HouseholdAccess, *, meal_id: UUID, recipe_id: UUID) -> None:

    ingredients = await recipes.get_recipe_ingredients(household, recipe_id = recipe_id)
    used = {ingredient["fooditem_id"] for ingredient in ingredients}

    unused = {
        allocation["storage_id"]
        for allocation in await food_allocation_repository.get_active_food_allocations_by_household_id(household.connection, household.household_id)
        if allocation["meal_id"] == meal_id and allocation["fooditem_id"] not in used
    }

    if unused:
        await changes.update_food_allocations(
            household,
            meal_id = meal_id,
            amounts = {storage_id: Decimal("0") for storage_id in unused}
        )

async def reserve_recipe_food(household: HouseholdAccess, *, meal_id: UUID, recipe_id: UUID) -> dict:

    ingredients = await recipes.get_recipe_ingredients(household, recipe_id = recipe_id)
    reserved = [
        allocation
        for allocation in await food_allocation_repository.get_active_food_allocations_by_household_id(household.connection, household.household_id)
        if allocation["meal_id"] == meal_id
    ]

    still_needed = []

    for ingredient in ingredients:

        quantity = Decimal(ingredient["quantity"])

        for allocation in reserved:
            if allocation["fooditem_id"] == ingredient["fooditem_id"]:
                quantity -= convert_quantity(Decimal(allocation["allocated_quantity"]), allocation["unit"], ingredient["unit"]) or Decimal("0")

        if quantity > 0:
            still_needed.append({**dict(ingredient), "quantity": quantity})

    stock = await food_storage.get_available_food_storage_by_household_id(household)
    matches, reservations, _ = match_ingredients(still_needed, stock)

    for reservation in sorted(reservations, key = lambda item: str(item["storage_id"])):
        await food_allocations.create_food_allocation(
            household,
            meal_id = meal_id,
            storage_id = reservation["storage_id"],
            allocated_quantity = reservation["quantity"]
        )

    return {
        "meal_id": meal_id,
        "recipe_id": recipe_id,
        "reserved": reservations,
        "missing": [match for match in matches if match["missing"] > 0]
    }
