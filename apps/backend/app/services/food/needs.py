from datetime import date
from decimal import ROUND_UP, Decimal

from app.repositories.food import allocations as food_allocations
from app.services.food import storage as food_storage
from app.services.food.units import QUANTITY_STEP, convert_quantity
from app.services.households.access import HouseholdAccess
from app.services.meals import meals, recipes

# Read

async def get_food_needs(household: HouseholdAccess, *, local_date: date) -> list[dict]:
    """
    What to buy, worked out from the database each time: for each upcoming planned meal with a
    recipe, its ingredients minus the food reserved for it and minus food at home that is still free;
    plus stock that fell below what meals reserved from it.
    """

    planned = [meal for meal in await meals.get_meals_by_household_id(household) if meals.is_upcoming_meal(meal, local_date)]
    ingredients = await recipes.get_recipe_ingredients(household)
    allocations = await food_allocations.get_active_food_allocations_by_household_id(household.connection, household.household_id)

    by_recipe: dict = {}
    for ingredient in ingredients:
        by_recipe.setdefault(ingredient["recipe_id"], []).append(ingredient)

    by_meal: dict = {}
    for allocation in allocations:
        by_meal.setdefault(allocation["meal_id"], []).append(allocation)

    needs: dict = {}

    def add(fooditem_id, name, unit, quantity, meal_description):
        need = needs.setdefault((fooditem_id, unit.casefold()), {"fooditem_id": fooditem_id, "name": name, "quantity": Decimal("0"), "unit": unit, "meals": []})
        need["quantity"] += quantity
        if meal_description not in need["meals"]:
            need["meals"].append(meal_description)

    for meal in planned:

        for ingredient in by_recipe.get(meal["recipe_id"], []):

            reserved = Decimal("0")

            for allocation in by_meal.get(meal["meal_id"], []):
                if allocation["fooditem_id"] == ingredient["fooditem_id"]:
                    reserved += convert_quantity(Decimal(allocation["allocated_quantity"]), allocation["unit"], ingredient["unit"]) or Decimal("0")

            missing = Decimal(ingredient["quantity"]) - reserved

            if missing > 0:
                add(ingredient["fooditem_id"], ingredient["name"], ingredient["unit"], missing, meal["description"])

    # Food at home that is still free only needs reserving, not buying
    for storage in await food_storage.get_available_food_storage_by_household_id(household):

        free = Decimal(storage["current_quantity"]) - Decimal(storage["allocated_quantity"])

        for (fooditem_id, _), need in needs.items():
            if fooditem_id == storage["fooditem_id"] and free > 0:
                covered = min(need["quantity"], convert_quantity(free, storage["unit"], need["unit"]) or Decimal("0"))
                need["quantity"] -= covered
                free -= convert_quantity(covered, need["unit"], storage["unit"]) or Decimal("0")

    # Stock below its reservations, including stock that has been used up
    meal_names = {meal["meal_id"]: meal["description"] for meal in await meals.get_meals_by_household_id(household)}
    counted = set()

    for allocation in allocations:

        if allocation["storage_id"] in counted:
            continue

        shortage = Decimal(allocation["storage_allocated_quantity"]) - Decimal(allocation["current_quantity"])

        if shortage > 0:
            counted.add(allocation["storage_id"])
            for other in allocations:
                if other["storage_id"] == allocation["storage_id"]:
                    add(allocation["fooditem_id"], allocation["name"], allocation["unit"], Decimal("0"), meal_names.get(other["meal_id"], "A planned meal"))
            needs[(allocation["fooditem_id"], allocation["unit"].casefold())]["quantity"] += shortage

    results = [{**need, "quantity": need["quantity"].quantize(QUANTITY_STEP, ROUND_UP)} for need in needs.values() if need["quantity"] > 0]
    return sorted(results, key = lambda need: need["name"].casefold())
