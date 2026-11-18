from datetime import datetime, timedelta, timezone
from uuid import UUID

from asyncpg import Connection, Record, UniqueViolationError
from fastapi import HTTPException

from app.repositories.auth import users
from app.repositories.households import households, invitations, memberships
from app.services.households.access import HouseholdAccess
from app.services.households.permissions import require_household_owner
from app.services.notifications.notifications import create_invitation_notification

# Create

async def create_invitation(
    household: HouseholdAccess,
    *,
    email: str,
    expires_in_days: int
) -> Record:

    require_household_owner(household)
    invitee = await users.get_user_by_email(household.connection, email.lower())

    if invitee is None or not invitee["is_active"]:
        raise HTTPException(status_code = 404, detail = "Active account not found")

    membership = await memberships.get_membership(
        household.connection,
        household_id = household.household_id,
        user_id = invitee["user_id"]
    )

    if membership is not None and membership["status"] == "ACTIVE":
        raise HTTPException(status_code = 409, detail = "This account is already a member")

    try:

        async with household.connection.transaction():

            # An invitation that ran out no longer stops a new one
            await invitations.expire_pending_invitations(
                household.connection,
                household_id = household.household_id,
                invitee_id = invitee["user_id"]
            )

            invitation = await invitations.create_invitation(
                household.connection,
                household_id = household.household_id,
                inviter_id = household.user_id,
                invitee_id = invitee["user_id"],
                expires_at = datetime.now(timezone.utc) + timedelta(days = expires_in_days)
            )

            await create_invitation_notification(
                household.connection,
                household_id = household.household_id,
                invitation_id = invitation["invitation_id"],
                user_id = invitee["user_id"]
            )

            return invitation

    except UniqueViolationError as error:

        raise HTTPException(status_code = 409, detail = "This account already has an invitation waiting") from error

# Read

async def get_household_invitations(household: HouseholdAccess) -> list[Record]:

    require_household_owner(household)
    return await invitations.get_invitations_by_household_id(household.connection, household.household_id)

async def get_my_invitations(connection: Connection, *, user_id: UUID) -> list[Record]:

    return await invitations.get_pending_invitations_by_invitee_id(connection, user_id)

# Update

async def accept_invitation(
    connection: Connection,
    *,
    invitation_id: UUID,
    user_id: UUID
) -> Record:

    async with connection.transaction():

        invitation = await invitations.get_invitation_for_update(
            connection,
            invitation_id = invitation_id,
            invitee_id = user_id
        )

        if invitation is None:
            raise HTTPException(status_code = 404, detail = "Invitation not found")

        if invitation["status"] != "PENDING" or not invitation["is_valid"]:
            raise HTTPException(status_code = 409, detail = "Invitation is no longer available")
        
        await memberships.join_household(
            connection,
            household_id = invitation["household_id"],
            user_id = user_id
        )

        await invitations.update_invitation_status(
            connection,
            invitation_id = invitation_id,
            status = "ACCEPTED"
        )

        return await households.get_household_by_id(connection, invitation["household_id"])

async def decline_invitation(
    connection: Connection,
    *,
    invitation_id: UUID,
    user_id: UUID
) -> None:

    async with connection.transaction():

        invitation = await invitations.get_invitation_for_update(
            connection,
            invitation_id = invitation_id,
            invitee_id = user_id
        )

        if invitation is None:
            raise HTTPException(status_code = 404, detail = "Invitation not found")

        if invitation["status"] != "PENDING" or not invitation["is_valid"]:
            raise HTTPException(status_code = 409, detail = "Invitation is no longer available")

        await invitations.update_invitation_status(
            connection,
            invitation_id = invitation_id,
            status = "DECLINED"
        )
