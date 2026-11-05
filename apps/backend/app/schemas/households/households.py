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

# Create

class HouseholdCreate(BaseModel):
    """ Request: Create a household """

    model_config = ConfigDict(extra = "forbid")

    display_name: HouseholdName

# Read

class HouseholdResponse(BaseModel):
    """ Response: Household information """

    household_id: UUID
    display_name: str
    created_at: datetime
    updated_at: datetime

class HouseholdSummaryResponse(HouseholdResponse):
    """ Response: A household, the current user's role and whether they share their food preferences with it """

    role: Literal["OWNER", "MEMBER"]
    shares_food_preferences: bool

# Update

class HouseholdUpdate(BaseModel):
    """ Request: Update a household's name """

    model_config = ConfigDict(extra = "forbid")

    display_name: HouseholdName
