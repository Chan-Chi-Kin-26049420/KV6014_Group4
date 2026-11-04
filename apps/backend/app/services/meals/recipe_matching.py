from datetime import datetime, timedelta, timezone
from decimal import ROUND_DOWN, ROUND_UP, Decimal

from app.services.food import storage as food_storage
from app.services.food.units import QUANTITY_STEP, convert_quantity
from app.services.households.access import HouseholdAccess
from app.services.meals import recipes

# Food at home this long counts as waiting to be used
LONG_STORED = timedelta(days = 7)

# Read

def is_use_first(storage, now: datetime) -> bool:

    return storage["is_leftover"] or storage["is_opened"] or storage["created_at"] <= now - LONG_STORED

def match_ingredients(ingredients, stock, *, now: datetime | None = None) -> tuple[list[dict], list[dict], list[str]]:
    """
    Cover each ingredient from unreserved food with the same name, leftovers and opened food first.
    Returns how much of each ingredient is covered, the reservations that would cover it (in each
    stock record's own unit), and the use-first food it would use.
    """

    now = now or datetime.now(timezone.utc)
    rank = lambda storage: (0 if storage["is_leftover"] else 1 if storage["is_opened"] else 2, storage["created_at"])

    free = {storage["storage_id"]: Decimal(storage["current_quantity"]) - Decimal(storage["allocated_quantity"]) for storage in stock}
    by_name: dict[str, list] = {}

    for storage in sorted(stock, key = rank):
        by_name.setdefault(storage["name"].casefold(), []).append(storage)

    matches, reservations, uses_first = [], [], []

    for ingredient in ingredients:

        need = Decimal(ingredient["quantity"])
        remaining = need
        available = Decimal("0")

        for storage in by_name.get(ingredient["name"].casefold(), []):

            spare = free[storage["storage_id"]]
            spare_here = convert_quantity(spare, storage["unit"], ingredient["unit"]) if spare > 0 else None

            if spare_here is None:
                continue

            available += spare_here

            if remaining <= 0:
                continue

            # Reserve in the stock record's unit, never more than is free
            take = convert_quantity(min(remaining, spare_here), ingredient["unit"], storage["unit"]).quantize(QUANTITY_STEP, ROUND_DOWN)

            if take <= 0:
                continue

            free[storage["storage_id"]] -= take
            remaining -= convert_quantity(take, storage["unit"], ingredient["unit"])
            reservations.append({"storage_id": storage["storage_id"], "name": storage["name"], "quantity": take, "unit": storage["unit"]})

            if is_use_first(storage, now) and storage["name"] not in uses_first:
                uses_first.append(storage["name"])

        matches.append({
            "name": ingredient["name"],
            "quantity": need,
            "unit": ingredient["unit"],
            "available": available.quantize(QUANTITY_STEP, ROUND_DOWN),
            "missing": max(remaining, Decimal("0")).quantize(QUANTITY_STEP, ROUND_UP)
        })

    return matches, reservations, uses_first

def recipe_match(recipe: dict, ingredients, stock, *, source_type: str = "USER", reason: str | None = None) -> dict:

    matches, _, uses_first = match_ingredients(ingredients, stock)

    return {
        "recipe_id": recipe.get("recipe_id"),
        "name": recipe["name"],
        "instructions": recipe["instructions"],
        "servings": recipe["servings"],
        "source_type": source_type,
        "reason": reason,
        "ingredients": matches,
        "missing_count": sum(1 for match in matches if match["missing"] > 0),
        "uses_first": uses_first
    }

# The household's own recipes that the food at home can make, closest first
async def get_recipe_matches(household: HouseholdAccess) -> list[dict]:

    saved = await recipes.get_recipes_by_household_id(household)
    ingredients = await recipes.get_recipe_ingredients(household)
    stock = await food_storage.get_available_food_storage_by_household_id(household)

    by_recipe: dict = {}

    for ingredient in ingredients:
        by_recipe.setdefault(ingredient["recipe_id"], []).append(ingredient)

    results = []

    for recipe in saved:

        if recipe["recipe_id"] not in by_recipe:
            continue

        result = recipe_match(dict(recipe), by_recipe[recipe["recipe_id"]], stock)

        # A recipe needing nothing that is at home is not a match
        if any(match["available"] > 0 for match in result["ingredients"]):
            results.append(result)

    return sorted(results, key = lambda result: (result["missing_count"], -len(result["uses_first"]), result["name"].casefold()))
