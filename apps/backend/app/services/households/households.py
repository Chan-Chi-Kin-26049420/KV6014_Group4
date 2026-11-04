from uuid import UUID

from fastapi import HTTPException

from asyncpg import Connection, Record

from app.repositories.households import households, memberships
from app.services.households.access import HouseholdAccess
from app.services.households.permissions import require_household_owner

# Create

async def create_household(
    connection: Connection,
    *,
    user_id: UUID,
    display_name: str
) -> Record:

    async with connection.transaction():

        household = await households.create_household(
            connection,
            display_name
        )

        await memberships.create_membership(
            connection,
            household_id = household["household_id"],
            user_id = user_id,
            role = "OWNER"
        )

    return household

# Read

async def get_active_households_by_user_id(
    connection: Connection,
    *,
    user_id: UUID
) -> list[Record]:
    """List only households with an active membership for this user."""

    return await households.get_active_households_by_user_id(connection, user_id)

# Update

async def get_household_members(household: HouseholdAccess) -> list[Record]:

    return await memberships.get_active_memberships_by_household_id(household.connection, household.household_id)

async def update_household_display_name(
    household: HouseholdAccess,
    *,
    display_name: str
) -> Record:

    require_household_owner(household)

    updated_household = await households.update_household_display_name(
        household.connection,
        household_id = household.household_id,
        display_name = display_name
    )

    if updated_household is None:
        raise HTTPException(
            status_code = 404,
            detail = "Household not found"
        )

    return updated_household
