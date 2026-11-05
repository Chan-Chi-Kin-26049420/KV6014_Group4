from typing import Literal
from uuid import UUID

from asyncpg import Connection, Record

# Create

async def create_membership(
    connection: Connection,
    *,
    household_id: UUID,
    user_id: UUID,
    role: Literal["OWNER", "MEMBER"] = "MEMBER"
) -> Record:

    return await connection.fetchrow(
        """
        INSERT INTO household_memberships (household_id, user_id, role)
        VALUES ($1, $2, $3)
        RETURNING *
        """,
        household_id,
        user_id,
        role
    )

async def join_household(
    connection: Connection,
    *,
    household_id: UUID,
    user_id: UUID
) -> Record:
    """Join once, reactivating inactive membership without demoting an active owner."""

    return await connection.fetchrow(
        """
        INSERT INTO household_memberships (household_id, user_id, role)
        VALUES ($1, $2, 'MEMBER')
        ON CONFLICT (household_id, user_id) DO UPDATE
        SET status = 'ACTIVE',
            role = CASE WHEN household_memberships.status = 'ACTIVE'
                THEN household_memberships.role ELSE 'MEMBER' END,
            updated_at = CURRENT_TIMESTAMP
        RETURNING *
        """,
        household_id,
        user_id
    )

# Read

async def get_membership(
    connection: Connection,
    *,
    household_id: UUID,
    user_id: UUID
) -> Record | None:

    return await connection.fetchrow(
        """
        SELECT *
        FROM household_memberships
        WHERE household_id = $1 AND user_id = $2
        """,
        household_id,
        user_id
    )

# Active members with their names, owner first, then in the order they joined
async def get_active_memberships_by_household_id(
    connection: Connection,
    household_id: UUID
) -> list[Record]:

    return await connection.fetch(
        """
        SELECT memberships.*, users.display_name, users.email
        FROM household_memberships AS memberships
        JOIN users ON users.user_id = memberships.user_id
        WHERE memberships.household_id = $1 AND memberships.status = 'ACTIVE'
        ORDER BY memberships.role = 'OWNER' DESC, memberships.created_at, memberships.user_id
        """,
        household_id
    )

# Update

# Share with the listed households and stop sharing with the user's other ones
async def update_food_preference_sharing(
    connection: Connection,
    *,
    user_id: UUID,
    household_ids: list[UUID]
) -> None:

    await connection.execute(
        """
        UPDATE household_memberships
        SET shares_food_preferences = household_id = ANY($2::uuid[]), updated_at = CURRENT_TIMESTAMP
        WHERE user_id = $1 AND shares_food_preferences IS DISTINCT FROM (household_id = ANY($2::uuid[]))
        """,
        user_id,
        household_ids
    )

async def update_membership_role(
    connection: Connection,
    *,
    household_id: UUID,
    user_id: UUID,
    role: Literal["OWNER", "MEMBER"]
) -> Record | None:

    return await connection.fetchrow(
        """
        UPDATE household_memberships
        SET role = $3, updated_at = CURRENT_TIMESTAMP
        WHERE household_id = $1 AND user_id = $2 AND status = 'ACTIVE'
        RETURNING *
        """,
        household_id,
        user_id,
        role
    )

async def deactivate_membership(
    connection: Connection,
    *,
    household_id: UUID,
    user_id: UUID
) -> Record | None:

    return await connection.fetchrow(
        """
        UPDATE household_memberships
        SET status = 'INACTIVE', updated_at = CURRENT_TIMESTAMP
        WHERE household_id = $1 AND user_id = $2 AND status = 'ACTIVE'
        RETURNING *
        """,
        household_id,
        user_id
    )

async def reactivate_membership(
    connection: Connection,
    *,
    household_id: UUID,
    user_id: UUID
) -> Record | None:

    return await connection.fetchrow(
        """
        UPDATE household_memberships
        SET status = 'ACTIVE', role = 'MEMBER', updated_at = CURRENT_TIMESTAMP
        WHERE household_id = $1 AND user_id = $2 AND status = 'INACTIVE'
        RETURNING *
        """,
        household_id,
        user_id
    )
