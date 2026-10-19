from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, StringConstraints

HouseholdName = Annotated[
    str,
    StringConstraints(
        strip_whitespace = True,
        min_length = 1,
        max_length = 100
    )
]

# Household

class HouseholdCreate(BaseModel):
    """ Request: Create a household """

    model_config = ConfigDict(extra = "forbid")

    display_name: HouseholdName

class HouseholdUpdate(BaseModel):
    """ Request: Update a household's name """

    model_config = ConfigDict(extra = "forbid")

    display_name: HouseholdName

class HouseholdResponse(BaseModel):
    """ Response: Household information """

    household_id: UUID
    display_name: str
    created_at: datetime
    updated_at: datetime

# Membership

class HouseholdMembershipResponse(BaseModel):
    """ Response: Household membership information """

    household_id: UUID
    user_id: UUID
    role: Literal["OWNER", "MEMBER"]
    status: Literal["ACTIVE", "INACTIVE"]
    created_at: datetime
    updated_at: datetime

# Invitation

class HouseholdInvitationCreate(BaseModel):
    """ Request: Invite a registered user to a household """

    model_config = ConfigDict(extra = "forbid")

    invitee_id: UUID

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
    