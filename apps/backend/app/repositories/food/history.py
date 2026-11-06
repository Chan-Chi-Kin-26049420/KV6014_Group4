from uuid import UUID

from asyncpg import Connection, Record

# Create

async def create_food_history(
    connection: Connection,
    *,
    household_id: UUID,
    storage_id: UUID,
    event_type: str,
    change_type: str,
    change_value: str | None,
    user_id: UUID,
    shopping_item_id: UUID | None = None
) -> Record:

    return await connection.fetchrow(
        """
        INSERT INTO food_history (household_id, storage_id, event_type, 
            change_type, change_value, user_id, shopping_item_id)
        VALUES ($1, $2, $3, $4, $5, $6, $7)
        RETURNING *
        """,
        household_id,
        storage_id,
        event_type,
        change_type,
        change_value,
        user_id,
        shopping_item_id
    )

# Read

async def get_food_history_by_storage_id(
    connection: Connection,
    *,
    household_id: UUID,
    storage_id: UUID
) -> list[Record]:

    return await connection.fetch(
        """
        SELECT history.*, users.display_name AS user_name
        FROM food_history AS history
        LEFT JOIN users ON users.user_id = history.user_id
        WHERE history.household_id = $1 AND history.storage_id = $2
        ORDER BY history.occurred_at DESC, history.history_id DESC
        """,
        household_id,
        storage_id
    )
