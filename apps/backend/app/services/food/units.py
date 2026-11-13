from decimal import Decimal

QUANTITY_STEP = Decimal("0.01")

UNITS = {
    "g": ("weight", Decimal("1")),
    "kg": ("weight", Decimal("1000")),
    "ml": ("volume", Decimal("1")),
    "l": ("volume", Decimal("1000"))
}

# Read

def convert_quantity(quantity: Decimal, from_unit: str, to_unit: str) -> Decimal | None:

    if from_unit.casefold() == to_unit.casefold():
        return quantity

    source = UNITS.get(from_unit.casefold())
    target = UNITS.get(to_unit.casefold())

    if source is None or target is None:
        return None

    source_kind, source_size = source
    target_kind, target_size = target

    if source_kind != target_kind:
        return None

    return quantity * source_size / target_size
