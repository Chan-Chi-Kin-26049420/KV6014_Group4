from uuid import UUID

from asyncpg import Connection, Record

# Read

async def get_meal_attendance_by_user_id(
    connection: Connection,
    *,
    household_id: UUID,
    meal_id: UUID,
    user_id: UUID
) -> Record | None:

    return await connection.fetchrow(
        """
        SELECT *
        FROM meal_attendance
        WHERE household_id = $1 AND meal_id = $2 AND user_id = $3
        """,
        household_id,
        meal_id,
        user_id
    )

async def get_meal_attendance_by_meal_id(
    connection: Connection,
    *,
    household_id: UUID,
    meal_id: UUID
) -> list[Record]:

    return await connection.fetch(
        """
        SELECT attendance.*
        FROM meal_attendance AS attendance
        JOIN household_memberships AS memberships
            ON memberships.household_id = attendance.household_id
            AND memberships.user_id = attendance.user_id
            AND memberships.status = 'ACTIVE'
        WHERE attendance.household_id = $1 AND attendance.meal_id = $2
        ORDER BY attendance.created_at, attendance.user_id
        """,
        household_id,
        meal_id
    )

# Update

async def upsert_meal_attendance(
    connection: Connection,
    *,
    household_id: UUID,
    meal_id: UUID,
    user_id: UUID,
    attendance_status: str
) -> Record:

    return await connection.fetchrow(
        """
        INSERT INTO meal_attendance (household_id, meal_id, user_id, attendance_status)
        VALUES ($1, $2, $3, $4)
        ON CONFLICT (meal_id, user_id)
        DO UPDATE SET
            attendance_status = EXCLUDED.attendance_status, updated_at = CURRENT_TIMESTAMP
        RETURNING *
        """,
        household_id,
        meal_id,
        user_id,
        attendance_status
    )

# Delete

async def delete_meal_attendance_by_meal_id(
    connection: Connection,
    *,
    household_id: UUID,
    meal_id: UUID
) -> None:

    await connection.execute(
        """
        DELETE FROM meal_attendance
        WHERE household_id = $1 AND meal_id = $2
        """,
        household_id,
        meal_id
    )
