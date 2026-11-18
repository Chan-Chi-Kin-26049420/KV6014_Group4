from decimal import ROUND_HALF_UP, Decimal

from pydantic import ValidationError

from app.schemas.food.intents import (
    FoodQuantity,
    FoodQuantityCalculation,
    FoodReductionIntent,
    FoodReductionConfirmation,
)
from app.schemas.food.storage import FoodStorageConsume
from app.services.food.units import QUANTITY_STEP, convert_quantity

class FoodQuantityError(ValueError):
    """ Raised when a requested food amount needs more information """

# Read

def resolve_food_quantity(
    record,
    data: FoodQuantity,
    *,
    base_quantity: Decimal | None = None
) -> Decimal:

    quantity = data.quantity
    stock_quantity = base_quantity if base_quantity is not None else record["current_quantity"]

    if data.quantity_mode == "all":
        quantity = stock_quantity

    elif data.quantity_mode == "fraction":
        quantity = min((stock_quantity * quantity).quantize(QUANTITY_STEP, ROUND_HALF_UP), stock_quantity)

    elif data.unit is not None and data.unit.casefold() != record["unit"].casefold():

        converted = convert_quantity(quantity, data.unit, record["unit"])

        if converted is None:
            raise FoodQuantityError(f"How much should be used or discarded in {record['unit']}? Package sizes and incompatible units cannot be inferred.")

        quantity = converted.quantize(QUANTITY_STEP, ROUND_HALF_UP)

    try:

        return FoodStorageConsume(quantity = quantity).quantity

    except ValidationError as error:

        raise FoodQuantityError(f"What exact positive quantity in {record['unit']} should be used or discarded? The amount must fit the supported range and have at most two decimal places.") from error

def resolve_food_reduction_intent(
    record,
    intent: FoodReductionIntent,
    *,
    base_quantity: Decimal | None = None
) -> tuple[FoodReductionConfirmation, FoodQuantityCalculation | None]:

    quantity = resolve_food_quantity(record, intent, base_quantity = base_quantity)
    calculation = None

    if intent.quantity_mode in ("fraction", "all"):
        calculation = FoodQuantityCalculation(
            quantity_mode = intent.quantity_mode,
            fraction = intent.quantity if intent.quantity_mode == "fraction" else Decimal("1"),
            base_quantity = base_quantity if base_quantity is not None else record["current_quantity"],
            unit = record["unit"]
        )

    return FoodReductionConfirmation(
        action = intent.action,
        storage_id = intent.storage_id,
        quantity = quantity
    ), calculation
