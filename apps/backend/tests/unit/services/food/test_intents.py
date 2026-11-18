from decimal import Decimal

import pytest

from app.schemas.food.intents import FoodQuantity
from app.services.food.intents import FoodQuantityError, resolve_food_quantity

def stored(quantity: str, unit: str) -> dict:

    return {"current_quantity": Decimal(quantity), "unit": unit}

# Read

@pytest.mark.parametrize(
    "record, data, expected",
    [
        (stored("1.25", "kg"), {"quantity_mode": "fraction", "quantity": "0.5"}, "0.63"),
        (stored("0.33", "kg"), {"quantity_mode": "fraction", "quantity": "0.5"}, "0.17"),
        (stored("1.00", "kg"), {"quantity": "125", "unit": "g"}, "0.13"),
        (stored("2.00", "l"), {"quantity": "330", "unit": "ml"}, "0.33")
    ]
)
def test_worked_out_amounts_are_rounded_to_what_stock_holds(record, data, expected):
    """
    Test
    1. Half the stock or another unit gives an amount with two decimal places, not a question
    """

    assert resolve_food_quantity(record, FoodQuantity(**data)) == Decimal(expected)

@pytest.mark.parametrize(
    "data, expected",
    [
        ({"quantity_mode": "all"}, "1250"),
        ({"quantity_mode": "fraction", "quantity": "0.5"}, "625")
    ]
)
def test_all_matching_stock_is_used_as_the_base(data, expected):
    """
    Test
    1. All and a fraction use the supplied total of the matching batches
    """

    record = stored("500", "g")

    assert resolve_food_quantity(
        record,
        FoodQuantity(**data),
        base_quantity = Decimal("1250")
    ) == Decimal(expected)

def test_amount_in_a_unit_that_cannot_be_converted_is_asked():
    """
    Test
    1. A package size cannot be guessed, so the member is asked for the amount
    """

    with pytest.raises(FoodQuantityError):
        resolve_food_quantity(stored("500", "g"), FoodQuantity(quantity = "1", unit = "pack"))
