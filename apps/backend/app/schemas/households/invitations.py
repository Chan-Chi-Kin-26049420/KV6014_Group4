from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field

# Create

class HouseholdInvitationCreate(BaseModel):
    """ Request: Invite a registered user to a household """

    model_config = ConfigDict(extra = "forbid")

    invitee_id: UUID

class HouseholdEmailInvitationCreate(BaseModel):
    """Request: Invite a registered account by email."""

    model_config = ConfigDict(extra = "forbid")

    email: EmailStr
    expires_in_days: int = Field(default = 7, ge = 1, le = 30)

# Read

class HouseholdInvitationResponse(BaseModel):
    """ Response: Household invitation information """

    invitation_id: UUID
    household_id: UUID
    inviter_id: UUID
    invitee_id: UUID
    status: Literal["PENDING", "ACCEPTED", "DECLINED", "REVOKED", "EXPIRED"]
    expires_at: datetime
    created_at: datetime
    updated_at: datetime

class HouseholdInvitationSummary(HouseholdInvitationResponse):
    """Response: An invitation with its household name."""

    household_name: str

class HouseholdSentInvitation(HouseholdInvitationResponse):
    """ Response: An invitation the household sent, with who it was for """

    invitee_email: str
    invitee_name: str
