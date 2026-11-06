from datetime import date
from decimal import ROUND_DOWN, ROUND_UP, Decimal

from asyncpg import Record

from app.schemas.shopping.plans import ShoppingCheck
from app.services.food import storage as food_storage
from app.services.food.needs import get_food_needs
from app.services.food.units import QUANTITY_STEP, convert_quantity
from app.services.households.access import HouseholdAccess

MORE_THAN_NEEDED_RATIO = Decimal("1.5")

# Read

async def get_shopping_checks(
    household: HouseholdAccess,
    *,
    items: list[Record],
    local_date: date
) -> dict:

    planned = [item for item in items if item["status"] == "PLANNED" and item["planned_quantity"] is not None]

    if not planned:
        return {}

    needs = await get_food_needs(household, local_date = local_date)
    stock = await food_storage.get_available_food_storage_by_household_id(household)

    return {
        item["shopping_item_id"]: get_shopping_check(item, needs = needs, stock = stock)
        for item in planned
    }

def get_shopping_check(item: Record, *, needs: list[dict], stock: list[Record]) -> ShoppingCheck:

    unit = item["unit"]
    quantity = Decimal(item["planned_quantity"])

    needed = sum_in_unit(
        ((need["quantity"], need["unit"]) for need in needs if need["fooditem_id"] == item["fooditem_id"]),
        unit
    )

    same_food = [storage for storage in stock if storage["fooditem_id"] == item["fooditem_id"]]

    free = sum_in_unit(
        ((max(storage["current_quantity"] - storage["allocated_quantity"], Decimal("0")), storage["unit"]) for storage in same_food),
        unit
    )

    reserved = sum_in_unit(
        ((storage["allocated_quantity"], storage["unit"]) for storage in same_food),
        unit
    )

    return ShoppingCheck(
        needed_quantity = needed.quantize(QUANTITY_STEP, ROUND_UP),
        free_quantity = free.quantize(QUANTITY_STEP, ROUND_DOWN),
        reserved_quantity = reserved.quantize(QUANTITY_STEP, ROUND_DOWN),
        warning = get_shopping_warning(quantity, needed = needed, free = free)
    )

def get_shopping_warning(quantity: Decimal, *, needed: Decimal, free: Decimal) -> str | None:

    if needed <= 0 and free >= quantity:
        return "ENOUGH_AT_HOME"

    if needed > 0 and quantity >= needed * MORE_THAN_NEEDED_RATIO:
        return "MORE_THAN_NEEDED"

    return None

def sum_in_unit(amounts, unit: str) -> Decimal:

    total = Decimal("0")

    for quantity, from_unit in amounts:

        converted = convert_quantity(Decimal(quantity), from_unit, unit)

        if converted is not None:
            total += converted

    return total
