from datetime import date
from decimal import Decimal
from json import dumps, loads
from uuid import UUID

from asyncpg import Record
from fastapi import HTTPException

from app.repositories.food import allocations as food_allocations, storage as food_storage
from app.repositories.meals import attendance, changes, meals, suggestions
from app.services.households.access import HouseholdAccess
from app.services.meals.meals import get_meal_by_id, get_meal_by_id_for_update, is_upcoming_meal, validate_local_date, validate_meal_date
from app.services.notifications.notifications import create_meal_change_notifications

# Create

async def create_meal_change(
    household: HouseholdAccess,
    *,
    meal_id: UUID,
    change_type: str,
    details: dict
) -> None:

    # Dates, ids and quantities are stored as text, as they are sent in responses
    record = await changes.create_meal_change(
        household.connection,
        household_id = household.household_id,
        meal_id = meal_id,
        user_id = household.user_id,
        change_type = change_type,
        details = dumps(details, default = str)
    )

    # The rest of the household is told in the same transaction, so a change that rolls back tells no one
    await create_meal_change_notifications(
        household.connection,
        household_id = household.household_id,
        meal_change_id = record["meal_change_id"],
        changed_by = household.user_id
    )

# Read

def quantity_label(quantity: Decimal, unit: str) -> str:

    return f"{Decimal(quantity).normalize():f} {unit}"

async def get_meal_changes_by_meal_id(
    household: HouseholdAccess,
    *,
    meal_id: UUID
) -> list[dict]:

    await get_meal_by_id(household, meal_id = meal_id)

    records = await changes.get_meal_changes_by_meal_id(
        household.connection,
        household_id = household.household_id,
        meal_id = meal_id
    )

    return [{**dict(record), "details": loads(record["details"])} for record in records]

async def get_affected_food(
    household: HouseholdAccess,
    *,
    meal_id: UUID,
    freed: dict[UUID, Decimal],
    free_before: dict[UUID, Decimal]
) -> list[dict]:
    """
    For each food whose reservation changed: how much was freed, how much is free before and after,
    and the other planned meals that still use it, so food with no other use can be found a new one
    """

    uses = await food_allocations.get_active_food_allocations_by_storage_ids(
        household.connection,
        household_id = household.household_id,
        storage_ids = list(freed),
        exclude_meal_id = meal_id
    )
    results = []

    for storage_id, quantity in freed.items():

        storage = await food_storage.get_food_storage_by_storage_id(
            household.connection,
            household_id = household.household_id,
            storage_id = storage_id
        )
        free_after = max(Decimal(storage["current_quantity"]) - Decimal(storage["allocated_quantity"]), Decimal("0"))

        results.append({
            "storage_id": storage_id,
            "name": storage["name"],
            "unit": storage["unit"],
            "freed": quantity,
            "free_before": free_before[storage_id],
            "free_after": free_after,
            "other_meals": [
                {"meal_id": use["meal_id"], "date": use["meal_date"], "type": use["meal_type"], "description": use["description"]}
                for use in uses
                if use["storage_id"] == storage_id
            ]
        })

    return sorted(results, key = lambda result: result["name"].casefold())

# Update

async def update_meal(
    household: HouseholdAccess,
    *,
    meal_id: UUID,
    local_date: date,
    fields: dict
) -> Record:
    """
    Rename, reschedule or change the remarks of a meal still to come. The reserved food stays with
    the meal; moving it to another day or meal asks members again who is eating.
    """

    validate_local_date(local_date)

    async with household.connection.transaction():

        meal = await get_meal_by_id_for_update(household, meal_id = meal_id)

        if not is_upcoming_meal(meal, local_date):
            raise HTTPException(
                status_code = 409,
                detail = "Only meals still to come can be changed"
            )

        meal_date = fields.get("meal_date", meal["meal_date"])
        meal_type = fields.get("meal_type", meal["meal_type"])
        description = fields.get("description", meal["description"])
        remarks = fields.get("remarks", meal["remarks"]) or None
        validate_meal_date(meal_date, local_date)

        record = await meals.update_meal_details(
            household.connection,
            household_id = household.household_id,
            meal_id = meal_id,
            meal_date = meal_date,
            meal_type = meal_type,
            description = description,
            remarks = remarks
        )

        if (meal_date, meal_type) != (meal["meal_date"], meal["meal_type"]):

            await attendance.delete_meal_attendance_by_meal_id(
                household.connection,
                household_id = household.household_id,
                meal_id = meal_id
            )
            await create_meal_change(
                household,
                meal_id = meal_id,
                change_type = "RESCHEDULED",
                details = {"from_date": meal["meal_date"], "from_type": meal["meal_type"], "to_date": meal_date, "to_type": meal_type}
            )

        if description != meal["description"]:
            await create_meal_change(
                household,
                meal_id = meal_id,
                change_type = "RENAMED",
                details = {"from": meal["description"], "to": description}
            )

        if remarks != meal["remarks"]:
            await create_meal_change(
                household,
                meal_id = meal_id,
                change_type = "REMARKS_CHANGED",
                details = {"removed": remarks is None}
            )

        return record

async def cancel_meal(
    household: HouseholdAccess,
    *,
    meal_id: UUID
) -> dict:
    """
    Cancel a planned meal in one transaction: its reserved food is freed, its open wishes are declined,
    and the freed food is returned with whether another meal still uses it
    """

    async with household.connection.transaction():

        meal = await get_meal_by_id_for_update(household, meal_id = meal_id)

        if meal["status"] != "PLANNED":
            raise HTTPException(
                status_code = 409,
                detail = "Only a planned meal can be cancelled"
            )

        allocations = await food_allocations.get_active_food_allocations_by_meal_id(
            household.connection,
            household_id = household.household_id,
            meal_id = meal_id
        )
        freed: dict[UUID, Decimal] = {}
        free_before: dict[UUID, Decimal] = {}

        # Lock stock in a stable order so concurrent changes cannot deadlock
        for allocation in sorted(allocations, key = lambda record: (str(record["storage_id"]), str(record["allocation_id"]))):

            storage_id = allocation["storage_id"]
            storage = await food_storage.get_food_storage_by_storage_id_for_update(
                household.connection,
                household_id = household.household_id,
                storage_id = storage_id
            )

            if storage_id not in free_before:
                free_before[storage_id] = max(Decimal(storage["current_quantity"]) - Decimal(storage["allocated_quantity"]), Decimal("0"))

            await food_storage.decrease_allocated_quantity(
                household.connection,
                household_id = household.household_id,
                storage_id = storage_id,
                allocated_quantity = allocation["allocated_quantity"]
            )
            await food_allocations.update_food_allocation_status(
                household.connection,
                household_id = household.household_id,
                allocation_id = allocation["allocation_id"],
                status = "RELEASED"
            )
            freed[storage_id] = freed.get(storage_id, Decimal("0")) + Decimal(allocation["allocated_quantity"])

        await suggestions.decline_open_meal_suggestions_by_meal_id(
            household.connection,
            household_id = household.household_id,
            meal_id = meal_id
        )

        record = await meals.update_meal_status(
            household.connection,
            household_id = household.household_id,
            meal_id = meal_id,
            status = "CANCELLED"
        )

        await create_meal_change(
            household,
            meal_id = meal_id,
            change_type = "CANCELLED",
            details = {"freed_count": len(freed)}
        )

        return {
            "meal": record,
            "released": await get_affected_food(household, meal_id = meal_id, freed = freed, free_before = free_before) if freed else []
        }

async def update_food_allocations(
    household: HouseholdAccess,
    *,
    meal_id: UUID,
    amounts: dict[UUID, Decimal]
) -> list[dict]:
    """
    Set how much of each listed food a planned meal has reserved, in one transaction: zero removes it,
    more is reserved only while that much is free, and food not listed is left as it is. Each food
    ends with one reservation, so earlier separate ones are combined.
    """

    async with household.connection.transaction():

        # Lock the meal first, as completing it does, so the two cannot interleave
        meal = await get_meal_by_id_for_update(household, meal_id = meal_id)

        if meal["status"] != "PLANNED":
            raise HTTPException(
                status_code = 409,
                detail = "Reserved food can only change for a planned meal"
            )

        rows_by_storage: dict[UUID, list] = {}

        for allocation in await food_allocations.get_active_food_allocations_by_meal_id(
            household.connection,
            household_id = household.household_id,
            meal_id = meal_id
        ):
            rows_by_storage.setdefault(allocation["storage_id"], []).append(allocation)

        freed: dict[UUID, Decimal] = {}
        free_before: dict[UUID, Decimal] = {}

        # Lock stock in a stable order so concurrent changes cannot deadlock
        for storage_id in sorted(amounts, key = str):

            target = amounts[storage_id]
            rows = rows_by_storage.get(storage_id, [])
            reserved = sum((Decimal(row["allocated_quantity"]) for row in rows), Decimal("0"))

            if target == reserved and len(rows) <= 1:
                continue

            storage = await food_storage.get_food_storage_by_storage_id_for_update(
                household.connection,
                household_id = household.household_id,
                storage_id = storage_id
            )

            if storage is None:
                raise HTTPException(
                    status_code = 404,
                    detail = "Food storage not found"
                )

            food = await food_storage.get_food_storage_by_storage_id(household.connection, household_id = household.household_id, storage_id = storage_id)
            free = max(Decimal(storage["current_quantity"]) - Decimal(storage["allocated_quantity"]), Decimal("0"))

            await update_reserved_stock(household, storage = storage, name = food["name"], reserved = reserved, target = target)
            await update_meal_allocations(household, meal_id = meal_id, storage_id = storage_id, rows = rows, target = target)

            if target == reserved:
                continue

            await create_reservation_change(household, meal_id = meal_id, storage = storage, name = food["name"], rows = rows, reserved = reserved, target = target)
            freed[storage_id] = reserved - target
            free_before[storage_id] = free

        return await get_affected_food(household, meal_id = meal_id, freed = freed, free_before = free_before) if freed else []

async def update_reserved_stock(household: HouseholdAccess, *, storage: Record, name: str, reserved: Decimal, target: Decimal) -> None:
    """ Move the food's reserved total by the difference; more is reserved only while that much is free """

    free = max(Decimal(storage["current_quantity"]) - Decimal(storage["allocated_quantity"]), Decimal("0"))

    if target > reserved:

        if storage["status"] != "AVAILABLE" or await food_storage.increase_allocated_quantity(
            household.connection,
            household_id = household.household_id,
            storage_id = storage["storage_id"],
            allocated_quantity = target - reserved
        ) is None:
            raise HTTPException(
                status_code = 409,
                detail = f"Only {quantity_label(free, storage['unit'])} more {name} is free"
            )

    elif target < reserved:
        await food_storage.decrease_allocated_quantity(
            household.connection,
            household_id = household.household_id,
            storage_id = storage["storage_id"],
            allocated_quantity = reserved - target
        )

async def update_meal_allocations(household: HouseholdAccess, *, meal_id: UUID, storage_id: UUID, rows: list, target: Decimal) -> None:
    """ One reservation per food: keep the first with the new amount, release any others """

    if target > 0 and rows:
        await food_allocations.update_food_allocation_quantity(
            household.connection,
            household_id = household.household_id,
            allocation_id = rows[0]["allocation_id"],
            allocated_quantity = target
        )
    elif target > 0:
        await food_allocations.create_food_allocation(
            household.connection,
            household_id = household.household_id,
            storage_id = storage_id,
            meal_id = meal_id,
            allocated_quantity = target
        )

    for row in rows[1:] if target > 0 else rows:
        await food_allocations.update_food_allocation_status(
            household.connection,
            household_id = household.household_id,
            allocation_id = row["allocation_id"],
            status = "RELEASED"
        )

async def create_reservation_change(household: HouseholdAccess, *, meal_id: UUID, storage: Record, name: str, rows: list, reserved: Decimal, target: Decimal) -> None:
    """ Record on the meal whether the food was reserved, released or changed """

    if not rows:
        change_type, details = "FOOD_RESERVED", {"quantity": target}
    elif target == 0:
        change_type, details = "FOOD_RELEASED", {"quantity": reserved}
    else:
        change_type, details = "FOOD_CHANGED", {"from": reserved, "to": target}

    await create_meal_change(
        household,
        meal_id = meal_id,
        change_type = change_type,
        details = {"storage_id": storage["storage_id"], "name": name, "unit": storage["unit"], **details}
    )
