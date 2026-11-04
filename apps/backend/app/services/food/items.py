from asyncpg import Record

from app.repositories.food import items as food_items
from app.services.households.access import HouseholdAccess

# Create

# Reuse a common or household item with the same name, ignoring case
async def get_or_create_food_item(
    household: HouseholdAccess,
    *,
    name: str,
    category: str | None,
    default_unit: str
) -> Record:

    item = await food_items.get_visible_food_item_by_name(
        household.connection,
        household_id = household.household_id,
        name = name
    )

    if item is not None:
        return item

    return await food_items.create_food_item(
        household.connection,
        scope_household_id = household.household_id,
        name = name,
        category = category,
        default_unit = default_unit
    )

# Read

async def get_visible_food_items_by_household_id(
    household: HouseholdAccess,
) -> list[Record]:

    return await food_items.get_visible_food_items_by_household_id(
        household.connection,
        household.household_id
    )
