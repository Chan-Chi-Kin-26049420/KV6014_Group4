from asyncpg import Record

from app.repositories.food import items as food_items
from app.services.households.access import HouseholdAccess

# Create

async def create_food_item(
    household: HouseholdAccess,
    *,
    name: str,
    category: str | None,
    default_unit: str
) -> Record:

    return await food_items.create_food_item(
        household.connection,
        scope_household_id = household.household_id,
        name = name,
        category = category,
        default_unit = default_unit
    )

async def get_or_create_food_item(
    household: HouseholdAccess,
    *,
    name: str,
    category: str | None,
    default_unit: str
) -> Record:

    items = await get_visible_food_items_by_household_id(household)
    item = next((item for item in items if item["name"].casefold() == name.casefold()), None)

    if item is not None:
        return item

    return await create_food_item(household, name = name, category = category, default_unit = default_unit)

# Read

async def get_visible_food_items_by_household_id(
    household: HouseholdAccess,
) -> list[Record]:

    return await food_items.get_visible_food_items_by_household_id(
        household.connection,
        household.household_id
    )
