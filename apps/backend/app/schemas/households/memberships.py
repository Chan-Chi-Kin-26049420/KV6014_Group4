from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel

# Read

class HouseholdMembershipResponse(BaseModel):
    """ Response: Household membership information """

    household_id: UUID
    user_id: UUID
    role: Literal["OWNER", "MEMBER"]
    status: Literal["ACTIVE", "INACTIVE"]
    created_at: datetime
    updated_at: datetime

class HouseholdMemberResponse(HouseholdMembershipResponse):
    """ Response: An active member of the household, with their name """

    display_name: str
    email: str
