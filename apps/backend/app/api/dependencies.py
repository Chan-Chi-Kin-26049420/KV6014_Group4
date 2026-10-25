"""Shared dependencies for API handlers."""

from typing import Annotated
from uuid import UUID

from asyncpg import Connection
from fastapi import Depends

from app.auth.backend import current_active_user
from app.db.dependencies import get_connection
from app.models.auth import User
from app.services.households.access import HouseholdAccess
from app.services.households.permissions import require_household_access

CurrentUser = Annotated[User, Depends(current_active_user)]
DatabaseConnection = Annotated[Connection, Depends(get_connection)]

# Read

async def get_household_member(
    household_id: UUID,
    connection: DatabaseConnection,
    user: CurrentUser
) -> HouseholdAccess:

    return await require_household_access(
        connection,
        household_id = household_id,
        user_id = user.user_id
    )

async def get_household_owner(
    household_id: UUID,
    connection: DatabaseConnection,
    user: CurrentUser
) -> HouseholdAccess:

    return await require_household_access(
        connection,
        household_id = household_id,
        user_id = user.user_id,
        required_role = "OWNER"
    )

# Two different HouseholdAccess types dependning on roles
CurrentHouseholdMember = Annotated[HouseholdAccess, Depends(get_household_member)]
CurrentHouseholdOwner = Annotated[HouseholdAccess, Depends(get_household_owner)]
