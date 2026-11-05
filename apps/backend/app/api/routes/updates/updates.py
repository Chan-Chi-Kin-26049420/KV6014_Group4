from typing import Annotated
from fastapi import APIRouter, Depends

from app.api.dependencies import CurrentHouseholdMember
from app.integrations.dependencies import get_qwen_client
from app.integrations.qwen import QwenClient
from app.schemas.updates.intents import UpdateInterpretation
from app.schemas.updates.receipts import ReceiptScanRequest, ReceiptScanResponse
from app.schemas.updates.updates import (
    UpdateConfirmation,
    UpdateConfirmationResponse,
    UpdateInterpretationRequest,
    UpdateReviewResponse,
    UpdateReview,
)
from app.services.updates import confirmation, interpretation, receipts, review

router = APIRouter()

# Create

@router.post(
    "/interpret",
    response_model = UpdateReviewResponse,
    response_model_exclude_unset = True
)
async def interpret_update(
    household: CurrentHouseholdMember,
    data: UpdateInterpretationRequest,
    qwen_client: Annotated[QwenClient, Depends(get_qwen_client)]
):

    return await interpretation.interpret_update(
        household,
        data = data,
        qwen_client = qwen_client
    )

@router.post(
    "/receipt",
    response_model = ReceiptScanResponse
)
async def scan_receipt(
    household: CurrentHouseholdMember,
    data: ReceiptScanRequest,
    qwen_client: Annotated[QwenClient, Depends(get_qwen_client)]
):

    # Membership is checked before the photo is sent anywhere
    return await receipts.scan_receipt(
        data = data,
        qwen_client = qwen_client
    )

# Update

@router.post(
    "/review",
    response_model = UpdateReviewResponse,
    response_model_exclude_unset = True
)
async def review_update_changes(
    household: CurrentHouseholdMember,
    data: UpdateReview
):

    return await review.review_update_changes(
        household,
        data = UpdateInterpretation(changes = data.changes, questions = []),
        local_date = data.local_date
    )

@router.post(
    "/confirm",
    response_model = UpdateConfirmationResponse
)
async def confirm_update_changes(
    household: CurrentHouseholdMember,
    data: UpdateConfirmation
):

    return await confirmation.confirm_update_changes(
        household,
        data = data
    )
