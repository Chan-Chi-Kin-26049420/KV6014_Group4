from uuid import UUID

from fastapi import APIRouter, Depends, status

from app.api.dependencies import (
    CurrentHouseholdOwner,
    CurrentUser,
    DatabaseConnection,
    get_household_member,
    get_household_owner,
)
from app.schemas.households.households import HouseholdResponse
from app.schemas.households.invitations import (
    HouseholdEmailInvitationCreate,
    HouseholdInvitationResponse,
    HouseholdInvitationSummary,
    HouseholdSentInvitation,
)
from app.services.households import invitations

router = APIRouter(tags = ["Household invitations"])

# Create

@router.post(
    "/households/{household_id}/invitations",
    response_model = HouseholdInvitationResponse,
    status_code = status.HTTP_201_CREATED,
    dependencies = [Depends(get_household_member), Depends(get_household_owner)]
)
async def invite_household_member(
    household: CurrentHouseholdOwner,
    data: HouseholdEmailInvitationCreate
):

    record = await invitations.create_invitation(
        household,
        email = str(data.email),
        expires_in_days = data.expires_in_days
    )

    return HouseholdInvitationResponse.model_validate(dict(record))

# Read

@router.get(
    "/households/{household_id}/invitations",
    response_model = list[HouseholdSentInvitation],
    dependencies = [Depends(get_household_member), Depends(get_household_owner)]
)
async def get_household_invitations(household: CurrentHouseholdOwner):

    records = await invitations.get_household_invitations(
        household
    )
    
    return [
        HouseholdSentInvitation.model_validate(dict(record)) 
        for record in records
    ]

@router.get("/users/me/invitations", response_model = list[HouseholdInvitationSummary])
async def get_my_invitations(connection: DatabaseConnection, user: CurrentUser):

    records = await invitations.get_my_invitations(
        connection, 
        user_id = user.user_id
    )
    
    return [
        HouseholdInvitationSummary.model_validate(dict(record)) 
        for record in records
    ]

# Update

@router.post("/users/me/invitations/{invitation_id}/accept", response_model = HouseholdResponse)
async def accept_household_invitation(
    invitation_id: UUID,
    connection: DatabaseConnection,
    user: CurrentUser
):

    record = await invitations.accept_invitation(
        connection,
        invitation_id = invitation_id,
        user_id = user.user_id
    )

    return HouseholdResponse.model_validate(dict(record))

@router.post(
    "/users/me/invitations/{invitation_id}/decline",
    status_code = status.HTTP_204_NO_CONTENT
)
async def decline_household_invitation(
    invitation_id: UUID,
    connection: DatabaseConnection,
    user: CurrentUser
):

    await invitations.decline_invitation(
        connection,
        invitation_id = invitation_id,
        user_id = user.user_id
    )
