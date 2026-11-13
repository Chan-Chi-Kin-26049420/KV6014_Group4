from datetime import date
from uuid import UUID

from fastapi import APIRouter, status

from app.api.dependencies import CurrentHouseholdMember
from app.schemas.shopping.plans import (
    ShoppingItemCreate,
    ShoppingItemResponse,
    ShoppingItemUpdate,
    ShoppingNeedsCreate,
    ShoppingNeedsResponse,
    ShoppingPlanCreate,
    ShoppingPlanResponse,
    ShoppingPlanSummary,
    ShoppingPlanUpdate,
)
from app.services.shopping import plans as shopping_plan_service

router = APIRouter()

# Create

@router.post(
    "/plans",
    response_model = ShoppingPlanSummary,
    status_code = status.HTTP_201_CREATED
)
async def create_shopping_plan(
    household: CurrentHouseholdMember,
    data: ShoppingPlanCreate,
):

    record = await shopping_plan_service.create_shopping_plan(
        household,
        name = data.name,
        shop_date = data.shop_date
    )

    return ShoppingPlanSummary.model_validate(dict(record))

@router.post(
    "/plans/{plan_id}/items",
    response_model = ShoppingItemResponse,
    status_code = status.HTTP_201_CREATED
)
async def create_shopping_item(
    household: CurrentHouseholdMember,
    plan_id: UUID,
    data: ShoppingItemCreate,
):

    record = await shopping_plan_service.create_shopping_item(
        household,
        plan_id = plan_id,
        name = data.name,
        category = data.category,
        quantity = data.quantity,
        unit = data.unit
    )

    return ShoppingItemResponse.model_validate(dict(record))

@router.post(
    "/plans/{plan_id}/needs",
    response_model = ShoppingNeedsResponse
)
async def create_shopping_items_from_needs(
    household: CurrentHouseholdMember,
    plan_id: UUID,
    data: ShoppingNeedsCreate,
):

    added_count = await shopping_plan_service.create_shopping_items_from_needs(
        household,
        plan_id = plan_id,
        local_date = data.local_date
    )

    return ShoppingNeedsResponse(added_count = added_count)

# Read

@router.get(
    "/plans",
    response_model = list[ShoppingPlanSummary]
)
async def get_shopping_plans_by_household_id(
    household: CurrentHouseholdMember,
):

    records = await shopping_plan_service.get_shopping_plans_by_household_id(
        household
    )
    
    return [
        ShoppingPlanSummary.model_validate(dict(record)) 
        for record in records
    ]

@router.get(
    "/plans/{plan_id}",
    response_model = ShoppingPlanResponse
)
async def get_shopping_plan_by_id(
    household: CurrentHouseholdMember,
    plan_id: UUID,
    local_date: date | None = None,
):

    plan = await shopping_plan_service.get_shopping_plan_with_items(
        household,
        plan_id = plan_id,
        local_date = local_date
    )

    return ShoppingPlanResponse.model_validate(plan)

# Update

@router.patch(
    "/plans/{plan_id}",
    response_model = ShoppingPlanSummary
)
async def update_shopping_plan(
    household: CurrentHouseholdMember,
    plan_id: UUID,
    data: ShoppingPlanUpdate,
):

    record = await shopping_plan_service.update_shopping_plan(
        household,
        plan_id = plan_id,
        changes = data.model_dump(exclude_unset = True)
    )

    return ShoppingPlanSummary.model_validate(dict(record))

@router.patch(
    "/plans/{plan_id}/items/{shopping_item_id}",
    response_model = ShoppingItemResponse
)
async def update_shopping_item(
    household: CurrentHouseholdMember,
    plan_id: UUID,
    shopping_item_id: UUID,
    data: ShoppingItemUpdate,
):

    record = await shopping_plan_service.update_shopping_item(
        household,
        plan_id = plan_id,
        shopping_item_id = shopping_item_id,
        quantity = data.quantity,
        unit = data.unit
    )

    return ShoppingItemResponse.model_validate(dict(record))

# Delete

@router.delete(
    "/plans/{plan_id}",
    status_code = status.HTTP_204_NO_CONTENT
)
async def delete_shopping_plan(
    household: CurrentHouseholdMember,
    plan_id: UUID,
):

    await shopping_plan_service.delete_shopping_plan(
        household, 
        plan_id = plan_id
    )

@router.delete(
    "/plans/{plan_id}/items/{shopping_item_id}",
    status_code = status.HTTP_204_NO_CONTENT
)
async def delete_shopping_item(
    household: CurrentHouseholdMember,
    plan_id: UUID,
    shopping_item_id: UUID,
):

    await shopping_plan_service.delete_shopping_item(
        household,
        plan_id = plan_id,
        shopping_item_id = shopping_item_id
    )
