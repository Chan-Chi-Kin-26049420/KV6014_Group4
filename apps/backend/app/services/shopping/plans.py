from datetime import date
from decimal import ROUND_UP, Decimal
from typing import Any
from uuid import UUID

from asyncpg import Record
from fastapi import HTTPException

from app.repositories.shopping import items as shopping_items, plans as shopping_plans
from app.services.food.items import get_or_create_food_item
from app.services.food.needs import get_food_needs
from app.services.food.units import QUANTITY_STEP, convert_quantity
from app.services.households.access import HouseholdAccess
from app.services.meals.meals import validate_local_date
from app.services.shopping.checks import get_shopping_checks

# Create

async def create_shopping_plan(
    household: HouseholdAccess,
    *,
    name: str,
    shop_date: date | None
) -> Record:

    return await shopping_plans.create_shopping_plan(
        household.connection,
        household_id = household.household_id,
        name = name,
        shop_date = shop_date,
        created_by = household.user_id
    )

async def create_shopping_item(
    household: HouseholdAccess,
    *,
    plan_id: UUID,
    name: str,
    category: str | None,
    quantity: Decimal,
    unit: str
) -> Record:

    async with household.connection.transaction():

        await get_open_shopping_plan_for_update(household, plan_id = plan_id)

        food_item = await get_or_create_food_item(
            household,
            name = name,
            category = category,
            default_unit = unit
        )

        await validate_food_not_on_plan(household, plan_id = plan_id, fooditem_id = food_item["fooditem_id"])

        return await shopping_items.create_shopping_item(
            household.connection,
            household_id = household.household_id,
            plan_id = plan_id,
            fooditem_id = food_item["fooditem_id"],
            planned_quantity = quantity,
            unit = unit
        )

async def create_shopping_items_from_needs(
    household: HouseholdAccess,
    *,
    plan_id: UUID,
    local_date: date
) -> int:

    validate_local_date(local_date)

    async with household.connection.transaction():

        await get_open_shopping_plan_for_update(household, plan_id = plan_id)

        listed: dict[UUID, list[list]] = {}

        for item in await shopping_items.get_shopping_items_by_plan_id(
            household.connection,
            household_id = household.household_id,
            plan_id = plan_id
        ):
            listed.setdefault(item["fooditem_id"], []).append([item["planned_quantity"], item["unit"]])

        added = 0

        for need in await get_food_needs(household, local_date = local_date):

            entries = listed.get(need["fooditem_id"], [])

            # A line with no amount means the member will buy what is needed
            if any(amount is None for amount, _ in entries):
                continue

            quantity = Decimal(need["quantity"])

            for entry in entries:

                spare = convert_quantity(Decimal(entry[0]), entry[1], need["unit"]) if entry[0] > 0 else None

                if spare is None:
                    continue

                covered = min(spare, quantity)
                quantity -= covered
                entry[0] = Decimal(entry[0]) - convert_quantity(covered, need["unit"], entry[1])

            quantity = quantity.quantize(QUANTITY_STEP, ROUND_UP)

            if quantity <= 0:
                continue

            await shopping_items.create_shopping_item(
                household.connection,
                household_id = household.household_id,
                plan_id = plan_id,
                fooditem_id = need["fooditem_id"],
                planned_quantity = quantity,
                unit = need["unit"]
            )

            added += 1

        return added

# Read

def validate_shopping_plan_open(plan: Record) -> None:

    if plan["status"] != "OPEN":
        raise HTTPException(
            status_code = 409,
            detail = "This shopping trip has already been recorded"
        )

async def get_open_shopping_plan_for_update(household: HouseholdAccess, *, plan_id: UUID) -> Record:

    plan = await shopping_plans.get_shopping_plan_for_update(
        household.connection,
        household_id = household.household_id,
        plan_id = plan_id
    )

    if plan is None:
        raise HTTPException(
            status_code = 404,
            detail = "Shopping plan not found"
        )

    validate_shopping_plan_open(plan)

    return plan

async def validate_food_not_on_plan(household: HouseholdAccess, *, plan_id: UUID, fooditem_id: UUID) -> None:

    items = await shopping_items.get_shopping_items_by_plan_id(
        household.connection,
        household_id = household.household_id,
        plan_id = plan_id
    )

    if any(item["fooditem_id"] == fooditem_id for item in items):
        raise HTTPException(
            status_code = 409,
            detail = "This food is already on the plan. Change its amount instead."
        )

async def get_shopping_plan_by_id(household: HouseholdAccess, *, plan_id: UUID) -> Record:

    plan = await shopping_plans.get_shopping_plan_by_id(
        household.connection,
        household_id = household.household_id,
        plan_id = plan_id
    )

    if plan is None:
        raise HTTPException(
            status_code = 404,
            detail = "Shopping plan not found"
        )

    return plan

async def get_shopping_plans_by_household_id(household: HouseholdAccess) -> list[Record]:

    return await shopping_plans.get_shopping_plans_by_household_id(
        household.connection,
        household.household_id
    )

async def get_shopping_item_by_id(household: HouseholdAccess, *, plan_id: UUID, shopping_item_id: UUID) -> Record:

    item = await shopping_items.get_shopping_item_by_id(
        household.connection,
        household_id = household.household_id,
        plan_id = plan_id,
        shopping_item_id = shopping_item_id
    )

    if item is None:
        raise HTTPException(
            status_code = 404,
            detail = "Shopping item not found"
        )

    return item

async def get_shopping_plan_with_items(
    household: HouseholdAccess,
    *,
    plan_id: UUID,
    local_date: date | None = None
) -> dict:

    plan = await get_shopping_plan_by_id(household, plan_id = plan_id)

    items = await shopping_items.get_shopping_items_by_plan_id(
        household.connection,
        household_id = household.household_id,
        plan_id = plan_id
    )

    checks = {}

    if local_date is not None and plan["status"] == "OPEN":
        validate_local_date(local_date)
        checks = await get_shopping_checks(household, items = items, local_date = local_date)

    return {
        **dict(plan),
        "items": [{**dict(item), "check": checks.get(item["shopping_item_id"])} for item in items]
    }

# Update

async def update_shopping_plan(
    household: HouseholdAccess,
    *,
    plan_id: UUID,
    changes: dict[str, Any]
) -> Record:

    async with household.connection.transaction():

        plan = await get_open_shopping_plan_for_update(household, plan_id = plan_id)

        await shopping_plans.update_shopping_plan(
            household.connection,
            household_id = household.household_id,
            plan_id = plan_id,
            name = changes.get("name", plan["name"]),
            shop_date = changes.get("shop_date", plan["shop_date"])
        )

        return await get_shopping_plan_by_id(household, plan_id = plan_id)

async def update_shopping_item(
    household: HouseholdAccess,
    *,
    plan_id: UUID,
    shopping_item_id: UUID,
    quantity: Decimal,
    unit: str
) -> Record:

    async with household.connection.transaction():

        await get_open_shopping_plan_for_update(household, plan_id = plan_id)
        await get_shopping_item_by_id(household, plan_id = plan_id, shopping_item_id = shopping_item_id)

        record = await shopping_items.update_shopping_item(
            household.connection,
            household_id = household.household_id,
            shopping_item_id = shopping_item_id,
            planned_quantity = quantity,
            unit = unit
        )

        if record is None:
            raise HTTPException(
                status_code = 409,
                detail = "This item has already been recorded"
            )

        return record

# Delete

async def delete_shopping_plan(household: HouseholdAccess, *, plan_id: UUID) -> None:

    deleted = await shopping_plans.delete_shopping_plan(
        household.connection,
        household_id = household.household_id,
        plan_id = plan_id
    )

    if not deleted:
        raise HTTPException(
            status_code = 404,
            detail = "Shopping plan not found"
        )

async def delete_shopping_item(household: HouseholdAccess, *, plan_id: UUID, shopping_item_id: UUID) -> None:

    async with household.connection.transaction():

        await get_open_shopping_plan_for_update(household, plan_id = plan_id)
        await get_shopping_item_by_id(household, plan_id = plan_id, shopping_item_id = shopping_item_id)

        await shopping_items.delete_shopping_item(
            household.connection,
            household_id = household.household_id,
            shopping_item_id = shopping_item_id
        )
