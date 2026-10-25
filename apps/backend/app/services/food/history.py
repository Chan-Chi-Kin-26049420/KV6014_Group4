from uuid import UUID

from asyncpg import Connection, Record

from app.repositories.food import history as food_history
from app.services.food.storage import get_food_storage_by_storage_id

# Read

async def get_food_history_by_storage_id(
    connection: Connection,
    *,
    household_id: UUID,
    user_id: UUID,
    storage_id: UUID
) -> list[Record]:

    await get_food_storage_by_storage_id(
        connection,
        household_id = household_id,
        user_id = user_id,
        storage_id = storage_id
    )

    return await food_history.get_food_history_by_storage_id(
        connection,
        household_id = household_id,
        storage_id = storage_id
    )