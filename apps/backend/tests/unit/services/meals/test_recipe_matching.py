from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4

from app.services.meals.recipe_matching import match_ingredients

NOW = datetime(2026, 11, 13, tzinfo = timezone.utc)

def stored(name: str, quantity: str, unit: str, allocated: str = "0") -> dict:

    return {
        "storage_id": uuid4(),
        "name": name,
        "current_quantity": Decimal(quantity),
        "allocated_quantity": Decimal(allocated),
        "unit": unit,
        "is_leftover": False,
        "is_opened": False,
        "created_at": NOW
    }

# Read

def test_food_in_another_unit_is_not_reported_missing():
    """
    Test
    1. An amount that does not fit two decimal places in the stored unit is still fully covered
    2. What is kept for the meal is rounded up to the next step the stock can hold
    """

    rice = stored("Rice", "1.00", "kg")

    matches, reservations, _ = match_ingredients([{"name": "Rice", "quantity": "333", "unit": "g"}], [rice], now = NOW)

    assert matches[0]["missing"] == Decimal("0")
    assert reservations == [{"storage_id": rice["storage_id"], "name": "Rice", "quantity": Decimal("0.34"), "unit": "kg"}]

def test_food_kept_never_exceeds_what_is_free():
    """
    Test
    1. Rounding up never takes more than is free
    2. The rest is reported missing
    """

    rice = stored("Rice", "0.50", "kg", allocated = "0.20")

    matches, reservations, _ = match_ingredients([{"name": "Rice", "quantity": "333", "unit": "g"}], [rice], now = NOW)

    assert reservations[0]["quantity"] == Decimal("0.30")
    assert matches[0]["missing"] == Decimal("33.00")
