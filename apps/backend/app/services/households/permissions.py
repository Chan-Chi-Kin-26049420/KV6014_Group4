from typing import Literal
from uuid import UUID

from asyncpg import Connection
from fastapi import HTTPException

from app.repositories.households import households, memberships
from app.services.households.access import HouseholdAccess

# Read

async def require_household_access(
    connection: Connection,
    *,
    household_id: UUID,
    user_id: UUID,
    required_role: Literal["MEMBER", "OWNER"] = "MEMBER"
) -> HouseholdAccess:

    # Resolve the household before checking the user's membership.
    household = await households.get_household_by_id(connection, household_id)

    if household is None:
        raise HTTPException(status_code = 404, detail = "Household not found")

    membership = await memberships.get_membership(
        connection,
        household_id = household_id,
        user_id = user_id
    )

    # Keep the existing member and owner rejection messages.
    if membership is None or membership["status"] != "ACTIVE":

        detail = (
            "Only active household owners can update the household"
            if required_role == "OWNER" else "Active household membership required"
        )
        
        raise HTTPException(status_code = 403, detail = detail)

    access = HouseholdAccess(
        connection = connection,
        household_id = household_id,
        user_id = user_id,
        role = membership["role"]
    )

    if required_role == "OWNER":
        require_household_owner(access)

    return access

def require_household_owner(access: HouseholdAccess) -> None:

    if access.role != "OWNER":
        raise HTTPException(
            status_code = 403,
            detail = "Only active household owners can update the household"
        )
