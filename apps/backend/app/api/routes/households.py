from fastapi import APIRouter, Depends, status

from app.api.dependencies import (
    CurrentUser,
    DatabaseConnection,
    CurrentHouseholdOwner,
    get_household_owner
)
from app.schemas.households.households import (
    HouseholdCreate,
    HouseholdResponse,
    HouseholdUpdate,
)
from app.services.households import households as household_service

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
