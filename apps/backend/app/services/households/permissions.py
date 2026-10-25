from uuid import UUID

from asyncpg import Connection
from fastapi import HTTPException

from app.repositories.households import households, memberships

# Check for active household membership

async def require_active_membership(
    connection: Connection,
    *,
    household_id: UUID,
    user_id: UUID
) -> None:

    household = await households.get_household_by_id(
        connection,
        household_id
    )

    if household is None:
        raise HTTPException(
            status_code = 404,
            detail = "Household not found"
        )

    membership = await memberships.get_membership(
        connection,
        household_id = household_id,
        user_id = user_id
    )

    if membership is None or membership["status"] != "ACTIVE":
        raise HTTPException(
            status_code = 403,
            detail = "Active household membership required"
        )
