from decimal import ROUND_HALF_UP, Decimal
from json import dumps
from uuid import UUID

from asyncpg import Record
from fastapi import HTTPException
from pydantic import ValidationError

from app.integrations.qwen import QwenClient, QwenError
from app.repositories.food import history as food_history, storage as food_storage
from app.repositories.shopping import items as shopping_items, plans as shopping_plans
from app.schemas.shopping.purchases import (
    ShoppingExtraPurchase,
    ShoppingPurchase,
    ShoppingReceiptItem,
    ShoppingReceiptResponse,
    ShoppingReceiptScan,
)
from app.schemas.updates.receipts import ReceiptItem
from app.services.food.items import get_or_create_food_item
from app.services.food.units import QUANTITY_STEP, convert_quantity
from app.services.households.access import HouseholdAccess
from app.services.shopping.plans import get_open_shopping_plan_for_update, get_shopping_plan_by_id
from app.services.shopping.prompts import shopping_receipt_system_prompt

# Create

async def create_shopping_purchases(
    household: HouseholdAccess,
    *,
    plan_id: UUID,
    purchases: list[ShoppingPurchase],
    extras: list[ShoppingExtraPurchase]
) -> int:

    async with household.connection.transaction():

        await get_open_shopping_plan_for_update(household, plan_id = plan_id)

        items = await shopping_items.get_shopping_items_by_plan_id(
            household.connection,
            household_id = household.household_id,
            plan_id = plan_id
        )

        planned = {item["shopping_item_id"]: item for item in items if item["status"] == "PLANNED"}
        validate_shopping_purchases(planned, purchases = purchases, extras = extras)

        added = 0

        for purchase in purchases:

            item = planned[purchase.shopping_item_id]
            unit = purchase.unit or item["unit"]
            storage = None

            if purchase.quantity > 0:
                storage = await create_bought_food_storage(household, fooditem_id = item["fooditem_id"], quantity = purchase.quantity, unit = unit)
                added += 1

            await shopping_items.update_shopping_item_purchase(
                household.connection,
                household_id = household.household_id,
                shopping_item_id = item["shopping_item_id"],
                status = "BOUGHT" if storage is not None else "NOT_BOUGHT",
                bought_quantity = purchase.quantity,
                bought_unit = unit,
                storage_id = storage["storage_id"] if storage is not None else None
            )

            if storage is not None:
                await create_bought_food_history(household, storage = storage, shopping_item_id = item["shopping_item_id"])

        for extra in extras:

            food_item = await get_or_create_food_item(
                household,
                name = extra.name,
                category = extra.category,
                default_unit = extra.unit
            )

            storage = await create_bought_food_storage(household, fooditem_id = food_item["fooditem_id"], quantity = extra.quantity, unit = extra.unit)

            item = await shopping_items.create_shopping_item(
                household.connection,
                household_id = household.household_id,
                plan_id = plan_id,
                fooditem_id = food_item["fooditem_id"],
                planned_quantity = None,
                unit = extra.unit,
                status = "BOUGHT",
                bought_quantity = extra.quantity,
                bought_unit = extra.unit,
                storage_id = storage["storage_id"]
            )

            await create_bought_food_history(household, storage = storage, shopping_item_id = item["shopping_item_id"])
            added += 1

        await shopping_plans.complete_shopping_plan(
            household.connection,
            household_id = household.household_id,
            plan_id = plan_id,
            completed_by = household.user_id
        )

        return added

async def create_bought_food_storage(household: HouseholdAccess, *, fooditem_id: UUID, quantity: Decimal, unit: str) -> Record:

    location = await food_storage.get_latest_storage_location_by_fooditem_id(
        household.connection,
        household_id = household.household_id,
        fooditem_id = fooditem_id
    )

    return await food_storage.create_food_storage(
        household.connection,
        household_id = household.household_id,
        fooditem_id = fooditem_id,
        current_quantity = quantity,
        unit = unit,
        storage_location = location
    )

async def create_bought_food_history(household: HouseholdAccess, *, storage: Record, shopping_item_id: UUID) -> None:

    await food_history.create_food_history(
        household.connection,
        household_id = household.household_id,
        storage_id = storage["storage_id"],
        event_type = "CREATED",
        change_type = "CURRENT_QUANTITY",
        change_value = str(storage["current_quantity"]),
        user_id = household.user_id,
        shopping_item_id = shopping_item_id
    )

# Read

def validate_shopping_purchases(
    planned: dict,
    *,
    purchases: list[ShoppingPurchase],
    extras: list[ShoppingExtraPurchase]
) -> None:

    answered = {purchase.shopping_item_id for purchase in purchases}

    if answered - planned.keys():
        raise HTTPException(
            status_code = 404,
            detail = "Shopping item not found"
        )

    if answered != planned.keys():
        raise HTTPException(
            status_code = 422,
            detail = "Say how much you bought of every item on the plan, or 0 if you did not buy it"
        )

    if not planned and not extras:
        raise HTTPException(
            status_code = 422,
            detail = "Add what you bought before recording this shopping trip"
        )

    # Food in a unit that cannot be compared would never count towards what meals need
    for purchase in purchases:

        item = planned[purchase.shopping_item_id]

        if purchase.quantity > 0 and purchase.unit and convert_quantity(Decimal("1"), purchase.unit, item["unit"]) is None:
            raise HTTPException(
                status_code = 422,
                detail = f"Record {item['name']} in {item['unit']}, or a unit that converts to it"
            )

async def scan_shopping_receipt(
    household: HouseholdAccess,
    *,
    plan_id: UUID,
    text: str,
    qwen_client: QwenClient
) -> ShoppingReceiptResponse:

    plan = await get_shopping_plan_by_id(household, plan_id = plan_id)

    if plan["status"] != "OPEN":
        raise HTTPException(
            status_code = 409,
            detail = "This shopping trip has already been recorded"
        )

    items = [
        item
        for item in await shopping_items.get_shopping_items_by_plan_id(
            household.connection,
            household_id = household.household_id,
            plan_id = plan_id
        )
        if item["status"] == "PLANNED"
    ]

    plan_items = [
        {"item": number, "name": item["name"], "quantity": str(item["planned_quantity"]), "unit": item["unit"]}
        for number, item in enumerate(items, start = 1)
    ]

    system_prompt = shopping_receipt_system_prompt + "\nJSON schema:\n" + dumps(ShoppingReceiptScan.model_json_schema(), separators = (",", ":"))

    try:

        result = await qwen_client.create_json_response(
            system_prompt = system_prompt,
            user_prompt = dumps({"plan_items": plan_items, "receipt_text": text}, ensure_ascii = False, separators = (",", ":"))
        )
        scan = ShoppingReceiptScan.model_validate(result)

    except QwenError as error:

        raise HTTPException(
            status_code = 503,
            detail = "The receipt could not be read. Please try again or enter what you bought."
        ) from error

    except ValidationError as error:

        raise HTTPException(
            status_code = 502,
            detail = "The receipt could not be read clearly. Please try another photo or enter what you bought."
        ) from error

    if any(match.item > len(items) for match in scan.matches) or len({match.item for match in scan.matches}) != len(scan.matches):
        raise HTTPException(
            status_code = 502,
            detail = "The receipt could not be read clearly. Please try another photo or enter what you bought."
        )

    if not scan.is_receipt or not (scan.matches or scan.extras):
        raise HTTPException(
            status_code = 422,
            detail = "No food could be read from this receipt. Take the photo in good light with the whole receipt flat and in view, or enter what you bought."
        )

    return ShoppingReceiptResponse(
        matches = [
            ShoppingReceiptItem(
                shopping_item_id = items[match.item - 1]["shopping_item_id"],
                quantity = rounded_quantity(match.quantity),
                unit = match.unit
            )
            for match in scan.matches
            if convert_quantity(Decimal("1"), match.unit, items[match.item - 1]["unit"]) is not None
        ],
        extras = [
            ReceiptItem(name = extra.name, quantity = rounded_quantity(extra.quantity), unit = extra.unit)
            for extra in scan.extras
        ]
    )

def rounded_quantity(quantity: Decimal) -> Decimal:

    return max(quantity.quantize(QUANTITY_STEP, ROUND_HALF_UP), QUANTITY_STEP)
