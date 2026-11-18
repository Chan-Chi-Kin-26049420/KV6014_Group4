from uuid import UUID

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

# Create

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

# Read

@router.get("", response_model = list[HouseholdSummaryResponse])
async def get_my_households(
    connection: DatabaseConnection,
    user: CurrentUser
):

    records = await household_service.get_active_households_by_user_id(
        connection,
        user_id = user.user_id
    )

    return [
        HouseholdSummaryResponse.model_validate(dict(record))
        for record in records
    ]

@router.get(
    "/{household_id}/members",
    response_model = list[HouseholdMemberResponse],
    dependencies = [Depends(get_household_member)]
)
async def get_household_members(household: CurrentHouseholdMember):

    records = await household_service.get_household_members(
        household
    )
    
    return [
        HouseholdMemberResponse.model_validate(dict(record)) 
        for record in records
    ]

@router.get(
    "/{household_id}/food-preferences",
    response_model = list[MemberFoodPreferencesResponse],
    dependencies = [Depends(get_household_member)]
)
async def get_shared_food_preferences(household: CurrentHouseholdMember):

    records = await preferences.get_shared_food_preferences(
        household
    )
    
    return [
        MemberFoodPreferencesResponse.model_validate(dict(record)) 
        for record in records
    ]

# Update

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

# Delete

@router.post(
    "/{household_id}/leave",
    status_code = status.HTTP_204_NO_CONTENT,
    dependencies = [Depends(get_household_member)]
)
async def leave_household(household: CurrentHouseholdMember):

    await household_service.leave_household(household)

@router.delete(
    "/{household_id}/members/{user_id}",
    status_code = status.HTTP_204_NO_CONTENT,
    dependencies = [Depends(get_household_member), Depends(get_household_owner)]
)
async def remove_household_member(
    household: CurrentHouseholdOwner,
    user_id: UUID
):

    await household_service.remove_household_member(
        household,
        user_id = user_id
    )
