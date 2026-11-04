from decimal import Decimal

from pydantic import ValidationError

from app.schemas.food.intents import (
    FoodQuantity,
    FoodQuantityCalculation,
    FoodReductionIntent,
    FoodReductionConfirmation,
)
from app.schemas.food.storage import FoodStorageConsume

class FoodQuantityError(ValueError):
    """ Raised when a requested food amount needs more information """

# Read

def resolve_food_quantity(record, data: FoodQuantity) -> Decimal:

    quantity = data.quantity

    if data.quantity_mode == "all":
        quantity = record["current_quantity"]

    elif data.quantity_mode == "fraction":
        quantity = record["current_quantity"] * quantity

    elif data.unit is not None and data.unit.casefold() != record["unit"].casefold():

        # Convert known weight and volume units only: unit -> (kind, size in g or ml)
        units = {
            "g": ("weight", Decimal("1")),
            "kg": ("weight", Decimal("1000")),
            "ml": ("volume", Decimal("1")),
            "l": ("volume", Decimal("1000"))
        }
        source = units.get(data.unit.casefold())
        target = units.get(record["unit"].casefold())

        if source is None or target is None:
            raise FoodQuantityError(f"How much should be used or discarded in {record['unit']}? Package sizes and incompatible units cannot be inferred.")

        source_kind, source_size = source
        target_kind, target_size = target

        if source_kind != target_kind:
            raise FoodQuantityError(f"How much should be used or discarded in {record['unit']}? Package sizes and incompatible units cannot be inferred.")

        quantity = quantity * source_size / target_size

    try:

        return FoodStorageConsume(quantity = quantity).quantity

    except ValidationError as error:

        raise FoodQuantityError(f"What exact positive quantity in {record['unit']} should be used or discarded? The amount must fit the supported range and have at most two decimal places.") from error

def resolve_food_reduction_intent(
    record,
    intent: FoodReductionIntent
) -> tuple[FoodReductionConfirmation, FoodQuantityCalculation | None]:

    # Calculate an exact amount and explain relative quantities for review
    quantity = resolve_food_quantity(record, intent)
    calculation = None

    if intent.quantity_mode in ("fraction", "all"):
        calculation = FoodQuantityCalculation(
            quantity_mode = intent.quantity_mode,
            fraction = intent.quantity if intent.quantity_mode == "fraction" else Decimal("1"),
            base_quantity = record["current_quantity"],
            unit = record["unit"]
        )

    return FoodReductionConfirmation(
        action = intent.action,
        storage_id = intent.storage_id,
        quantity = quantity
    ), calculation
