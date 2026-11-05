from uuid import UUID

from asyncpg import Connection, Record

# Create

async def create_meal_change(
    connection: Connection,
    *,
    household_id: UUID,
    meal_id: UUID,
    user_id: UUID,
    change_type: str,
    details: str
) -> Record:

    return await connection.fetchrow(
        """
        INSERT INTO meal_changes (household_id, meal_id, user_id, change_type, details)
        VALUES ($1, $2, $3, $4, $5::jsonb)
        RETURNING *
        """,
        household_id,
        meal_id,
        user_id,
        change_type,
        details
    )

# Read

async def get_meal_changes_by_meal_id(
    connection: Connection,
    *,
    household_id: UUID,
    meal_id: UUID
) -> list[Record]:

    return await connection.fetch(
        """
        SELECT changes.*, users.display_name AS user_name
        FROM meal_changes AS changes
        LEFT JOIN users ON users.user_id = changes.user_id
        WHERE changes.household_id = $1 AND changes.meal_id = $2
        ORDER BY changes.created_at DESC, changes.meal_change_id
        """,
        household_id,
        meal_id
    )
