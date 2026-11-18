from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends

from app.api.dependencies import CurrentHouseholdMember
from app.integrations.dependencies import get_qwen_client
from app.integrations.qwen import QwenClient
from app.schemas.shopping.plans import ShoppingPlanResponse
from app.schemas.shopping.purchases import ShoppingPurchases, ShoppingPurchasesResponse, ShoppingReceiptResponse
from app.schemas.updates.receipts import ReceiptScanRequest
from app.services.shopping import plans as shopping_plan_service, purchases as shopping_purchase_service

router = APIRouter()

# Create

@router.post(
    "/plans/{plan_id}/purchases",
    response_model = ShoppingPurchasesResponse
)
async def create_shopping_purchases(
    household: CurrentHouseholdMember,
    plan_id: UUID,
    data: ShoppingPurchases,
):

    added_count = await shopping_purchase_service.create_shopping_purchases(
        household,
        plan_id = plan_id,
        purchases = data.items,
        extras = data.extras
    )

    plan = await shopping_plan_service.get_shopping_plan_with_items(
        household, 
        plan_id = plan_id
    )

    return ShoppingPurchasesResponse(
        plan = ShoppingPlanResponse.model_validate(plan),
        added_count = added_count
    )

# Read

@router.post(
    "/plans/{plan_id}/receipt",
    response_model = ShoppingReceiptResponse
)
async def scan_shopping_receipt(
    household: CurrentHouseholdMember,
    plan_id: UUID,
    data: ReceiptScanRequest,
    qwen_client: Annotated[QwenClient, Depends(get_qwen_client)]
):

    return await shopping_purchase_service.scan_shopping_receipt(
        household,
        plan_id = plan_id,
        text = data.text,
        qwen_client = qwen_client
    )
