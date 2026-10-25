from uuid import UUID

from asyncpg import Record

from app.repositories.food import history as food_history
from app.services.food.storage import get_food_storage_by_storage_id
from app.services.households.access import HouseholdAccess

# Read

async def get_food_history_by_storage_id(
    household: HouseholdAccess,
    *,
    storage_id: UUID
) -> list[Record]:

    await get_food_storage_by_storage_id(
        household,
        storage_id = storage_id
    )

    return await food_history.get_food_history_by_storage_id(
        household.connection,
        household_id = household.household_id,
        storage_id = storage_id
    )
