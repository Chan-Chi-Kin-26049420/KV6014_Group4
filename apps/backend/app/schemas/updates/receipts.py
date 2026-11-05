from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

# Create

class ReceiptScanRequest(BaseModel):
    """ Request: Read the food from a receipt's text, read from the photo on the phone """

    model_config = ConfigDict(extra = "forbid", str_strip_whitespace = True)

    text: str = Field(min_length = 1, max_length = 4000)

# Read

class ReceiptItem(BaseModel):
    """ A food or drink bought, as AI Helper read it from the receipt """

    model_config = ConfigDict(extra = "forbid", str_strip_whitespace = True)

    name: str = Field(min_length = 1, max_length = 100)
    quantity: Decimal = Field(gt = 0, le = 100000, max_digits = 12, decimal_places = 3)
    unit: str = Field(min_length = 1, max_length = 20)

class ReceiptScan(BaseModel):
    """ AI Helper's reading of the receipt; also the JSON it is asked to return """

    model_config = ConfigDict(extra = "forbid")

    is_receipt: bool
    items: list[ReceiptItem] = Field(default_factory = list, max_length = 20)

class ReceiptScanResponse(BaseModel):
    """ Response: The food read from the receipt, for the member to check before sending to AI Helper """

    model_config = ConfigDict(extra = "forbid")

    items: list[ReceiptItem]
