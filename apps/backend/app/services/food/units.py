from decimal import Decimal

# Quantities are stored as NUMERIC(12, 2), so calculated amounts are rounded to this step before
# they are saved or shown: down for what is reserved or available, up for what is missing or to buy
QUANTITY_STEP = Decimal("0.01")

# Known weight and volume units: unit -> (kind, size in g or ml)
UNITS = {
    "g": ("weight", Decimal("1")),
    "kg": ("weight", Decimal("1000")),
    "ml": ("volume", Decimal("1")),
    "l": ("volume", Decimal("1000"))
}

# Read

def convert_quantity(quantity: Decimal, from_unit: str, to_unit: str) -> Decimal | None:
    """ Convert between the same unit or known weight and volume units; None when they cannot be compared """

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
