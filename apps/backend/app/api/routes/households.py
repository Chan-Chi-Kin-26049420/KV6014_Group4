from typing import Annotated
from uuid import UUID

from asyncpg import Connection
from fastapi import APIRouter, Depends, status

from app.auth.backend import current_active_user
from app.db.dependencies import get_connection
from app.models.auth import User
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
    connection: Annotated[Connection, Depends(get_connection)],
    user: Annotated[User, Depends(current_active_user)]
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
    response_model = HouseholdResponse
)
async def update_household_display_name(
    household_id: UUID,
    data: HouseholdUpdate,
    connection: Annotated[Connection, Depends(get_connection)],
    user: Annotated[User, Depends(current_active_user)]
) -> HouseholdResponse:

    household = await household_service.update_household_display_name(
        connection,
        household_id = household_id,
        user_id = user.user_id,
        display_name = data.display_name
    )

    return HouseholdResponse.model_validate(dict(household))
