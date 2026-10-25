from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict

# Create

class HouseholdInvitationCreate(BaseModel):
    """ Request: Invite a registered user to a household """

    model_config = ConfigDict(extra = "forbid")

    invitee_id: UUID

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
