from uuid import UUID

from asyncpg import Connection, Record

# Create

async def create_household(
    connection: Connection,
    display_name: str
) -> Record:

    return await connection.fetchrow(
        """
        INSERT INTO households (display_name)
        VALUES ($1)
        RETURNING *
        """,
        display_name
    )

# Read

async def get_household_by_id(
    connection: Connection,
    household_id: UUID
) -> Record | None:

    return await connection.fetchrow(
        """
        SELECT *
        FROM households
        WHERE household_id = $1
        """,
        household_id
    )

async def get_active_households_by_user_id(
    connection: Connection,
    user_id: UUID
) -> list[Record]:

    return await connection.fetch(
        """
        SELECT households.*, household_memberships.role, household_memberships.shares_food_preferences
        FROM households
        JOIN household_memberships
            ON household_memberships.household_id = households.household_id
        WHERE household_memberships.user_id = $1 AND household_memberships.status = 'ACTIVE'
        ORDER BY households.created_at, households.household_id
        """,
        user_id
    )

# Update

async def update_household_display_name(
    connection: Connection,
    *,
    household_id: UUID,
    display_name: str
) -> Record | None:

    return await connection.fetchrow(
        """
        UPDATE households
        SET display_name = $2, updated_at = CURRENT_TIMESTAMP
        WHERE household_id = $1
        RETURNING *
        """,
        household_id,
        display_name
    )
