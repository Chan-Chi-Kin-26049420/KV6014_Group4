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

    return await households.get_active_households_by_user_id(
        connection, 
        user_id
    )

# Update

async def get_household_members(household: HouseholdAccess) -> list[Record]:

    return await memberships.get_active_memberships_by_household_id(household.connection, household.household_id)

async def leave_household(household: HouseholdAccess) -> None:

    async with household.connection.transaction():

        members = await memberships.get_active_memberships_by_household_id(
            household.connection,
            household.household_id
        )

        others = [member for member in members if member["user_id"] != household.user_id]

        # Last member removes the empty household
        if not others:

            await households.delete_household(
                household.connection,
                household.household_id
            )

            return

        # An owner hands the household to the oldest remaining member
        if household.role == "OWNER":

            await memberships.update_membership_role(
                household.connection,
                household_id = household.household_id,
                user_id = others[0]["user_id"],
                role = "OWNER"
            )

        record = await memberships.deactivate_membership(
            household.connection,
            household_id = household.household_id,
            user_id = household.user_id
        )

        if record is None:

            raise HTTPException(
                status_code = 409,
                detail = "Household membership changed. Please try again."
            )

async def remove_household_member(household: HouseholdAccess, *, user_id: UUID) -> None:

    require_household_owner(household)

    if user_id == household.user_id:

        raise HTTPException(
            status_code = 422,
            detail = "Use leave to leave the household"
        )

    member = await memberships.get_membership(
        household.connection,
        household_id = household.household_id,
        user_id = user_id
    )

    if member is None or member["status"] != "ACTIVE":

        raise HTTPException(
            status_code = 404,
            detail = "Household member not found"
        )

    if member["role"] == "OWNER":

        raise HTTPException(
            status_code = 409,
            detail = "The household owner cannot be removed"
        )

    record = await memberships.deactivate_membership(
        household.connection,
        household_id = household.household_id,
        user_id = user_id
    )

    if record is None:

        raise HTTPException(
            status_code = 409,
            detail = "Household membership changed. Please try again."
        )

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
