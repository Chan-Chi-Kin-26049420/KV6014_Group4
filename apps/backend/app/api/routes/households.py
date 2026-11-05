from fastapi import APIRouter, Depends, status

from app.api.dependencies import (
    CurrentHouseholdMember,
    CurrentUser,
    DatabaseConnection,
    CurrentHouseholdOwner,
    get_household_member,
    get_household_owner
)
from app.schemas.households.households import (
    HouseholdCreate,
    HouseholdResponse,
    HouseholdSummaryResponse,
    HouseholdUpdate,
)
from app.schemas.households.memberships import HouseholdMemberResponse
from app.schemas.households.preferences import MemberFoodPreferencesResponse
from app.services.households import households as household_service, preferences

router = APIRouter(
    prefix = "/households",
    tags = ["Households"]
)

# Household: Create

@router.post(
    "",
    response_model = HouseholdResponse,
    status_code = status.HTTP_201_CREATED
)
async def create_household(
    data: HouseholdCreate,
    connection: DatabaseConnection,
    user: CurrentUser
) -> HouseholdResponse:

    household = await household_service.create_household(
        connection,
        user_id = user.user_id,
        display_name = data.display_name
    )

    return HouseholdResponse.model_validate(dict(household))

# Household: Read

@router.get("", response_model = list[HouseholdSummaryResponse])
async def get_my_households(
    connection: DatabaseConnection,
    user: CurrentUser
):

    records = await household_service.get_active_households_by_user_id(
        connection,
        user_id = user.user_id
    )

    return [HouseholdSummaryResponse.model_validate(dict(record)) for record in records]

@router.get(
    "/{household_id}/members",
    response_model = list[HouseholdMemberResponse],
    dependencies = [Depends(get_household_member)]
)
async def get_household_members(household: CurrentHouseholdMember):

    records = await household_service.get_household_members(household)
    return [HouseholdMemberResponse.model_validate(dict(record)) for record in records]

# Food preferences of the members who share them with this household; others are not listed
@router.get(
    "/{household_id}/food-preferences",
    response_model = list[MemberFoodPreferencesResponse],
    dependencies = [Depends(get_household_member)]
)
async def get_shared_food_preferences(household: CurrentHouseholdMember):

    records = await preferences.get_shared_food_preferences(household)
    return [MemberFoodPreferencesResponse.model_validate(dict(record)) for record in records]

# Household: Update

@router.patch(
    "/{household_id}",
    response_model = HouseholdResponse,
    dependencies = [Depends(get_household_owner)]
)
async def update_household_display_name(
    household: CurrentHouseholdOwner,
    data: HouseholdUpdate
) -> HouseholdResponse:

    record = await household_service.update_household_display_name(
        household,
        display_name = data.display_name
    )

    return HouseholdResponse.model_validate(dict(record))
