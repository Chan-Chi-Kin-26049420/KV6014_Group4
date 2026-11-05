from json import dumps

from fastapi import HTTPException
from pydantic import ValidationError

from app.integrations.qwen import QwenClient, QwenError
from app.schemas.updates.receipts import ReceiptScan, ReceiptScanRequest, ReceiptScanResponse
from app.services.updates.prompts import receipt_system_prompt

# Create

async def scan_receipt(
    *,
    data: ReceiptScanRequest,
    qwen_client: QwenClient
) -> ReceiptScanResponse:
    """ Turn a receipt's text into the food bought; the text is only passed on, never stored or logged """

    system_prompt = receipt_system_prompt + "\nJSON schema:\n" + dumps(ReceiptScan.model_json_schema(), separators = (",", ":"))

    try:

        result = await qwen_client.create_json_response(
            system_prompt = system_prompt,
            user_prompt = dumps({"receipt_text": data.text}, ensure_ascii = False, separators = (",", ":"))
        )
        scan = ReceiptScan.model_validate(result)

    except QwenError as error:

        raise HTTPException(
            status_code = 503,
            detail = "The receipt could not be read. Please try again or type what you bought."
        ) from error

    except ValidationError as error:

        raise HTTPException(
            status_code = 502,
            detail = "The receipt could not be read clearly. Please try another photo or type what you bought."
        ) from error

    if not scan.is_receipt or not scan.items:
        raise HTTPException(
            status_code = 422,
            detail = "No food could be read from this receipt. Take the photo in good light with the whole receipt flat and in view, or type what you bought."
        )

    return ReceiptScanResponse(items = scan.items)
