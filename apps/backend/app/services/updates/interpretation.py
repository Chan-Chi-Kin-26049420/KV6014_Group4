from json import dumps

from fastapi import HTTPException
from pydantic import ValidationError

from app.integrations.qwen import QwenClient, QwenError
from app.repositories.food import allocations as allocation_repository
from app.schemas.updates.intents import UpdateInterpretation
from app.schemas.updates.updates import UpdateInterpretationRequest, UpdateReviewResponse
from app.services.food import storage as food_storage
from app.services.households.access import HouseholdAccess
from app.services.meals import meals
from app.services.updates.prompts import update_system_prompt
from app.services.updates.review import review_update_changes

# Create

async def interpret_update(
    household: HouseholdAccess,
    *,
    data: UpdateInterpretationRequest,
    qwen_client: QwenClient
) -> UpdateReviewResponse:

    meals.validate_local_date(data.local_date)

    context, storage_by_id, meals_by_id, unfinished_by_id = await get_update_context(household, data = data)

    if data.clarifications:
        validate_clarifications(data.clarifications, storage_by_id = storage_by_id, meals_by_id = {**meals_by_id, **unfinished_by_id})
        context["clarifications"] = [answer.model_dump(mode = "json", exclude_none = True) for answer in data.clarifications]

    interpretation = await create_interpretation(qwen_client, context)

    if interpretation.questions:
        interpretation.changes = []

    validate_interpretation_records(interpretation, storage_by_id = storage_by_id, meals_by_id = meals_by_id, unfinished_by_id = unfinished_by_id)

    return await review_update_changes(household, data = interpretation, local_date = data.local_date)

async def create_interpretation(qwen_client: QwenClient, context: dict) -> UpdateInterpretation:

    system_prompt = update_system_prompt + "\nJSON schema:\n" + dumps(UpdateInterpretation.model_json_schema(), separators = (",", ":"))
    user_prompt = dumps(context, ensure_ascii = False, separators = (",", ":"))
    model = qwen_client.get_model()

    if len((system_prompt + user_prompt).encode("utf-8")) + model.default_output + 1024 > model.context_window:
        raise HTTPException(
            status_code = 422,
            detail = "There is too much household context for this model. Use the manual forms."
        )

    try:

        result = await qwen_client.create_json_response(
            system_prompt = system_prompt,
            user_prompt = user_prompt
        )
        return UpdateInterpretation.model_validate(result)

    except QwenError as error:

        raise HTTPException(
            status_code = 503,
            detail = "The update could not be interpreted. Please try again or use the manual forms."
        ) from error

    except ValidationError as error:

        raise HTTPException(
            status_code = 502,
            detail = "The suggested update was invalid. Please reword your update and try again."
        ) from error

# Read

async def get_update_context(household: HouseholdAccess, *, data: UpdateInterpretationRequest) -> tuple[dict, dict, dict, dict]:

    storage = await food_storage.get_available_food_storage_by_household_id(household)
    planned_meals = await meals.get_meals_by_household_id(household)
    storage_by_id = {str(record["storage_id"]): record for record in storage}
    
    meals_by_id = {
        str(record["meal_id"]): record
        for record in planned_meals
        if meals.is_upcoming_meal(record, data.local_date)
    }
    
    unfinished_by_id = {
        str(record["meal_id"]): record
        for record in planned_meals
        if meals.is_unfinished_meal(record, data.local_date)
    }

    reserved: dict[str, list] = {}

    for allocation in await allocation_repository.get_active_food_allocations_by_household_id(household.connection, household.household_id):
        if str(allocation["meal_id"]) in meals_by_id and str(allocation["storage_id"]) in storage_by_id:
            reserved.setdefault(str(allocation["meal_id"]), []).append({
                "storage_id": str(allocation["storage_id"]),
                "quantity": str(allocation["allocated_quantity"])
            })

    context = {
        "local_date": data.local_date.isoformat(),
        "text": data.text,
        "food": [
            {
                "storage_id": str(record["storage_id"]),
                "name": record["name"],
                "unit": record["unit"],
                **({"is_opened": True} if record["is_opened"] else {}),
                **({"food_state": "COOKED"} if record["food_state"] == "COOKED" else {}),
                **({"is_leftover": True} if record["is_leftover"] else {}),
                **({"location": record["storage_location"]} if record["storage_location"] else {})
            }
            for record in storage
        ],
        "meals": [
            {
                "meal_id": str(record["meal_id"]),
                "date": record["meal_date"].isoformat(),
                "type": record["meal_type"],
                "description": record["description"],
                **({"remarks": record["remarks"]} if record["remarks"] else {}),
                **({"reserved": reserved[meal_id]} if meal_id in reserved else {})
            }
            for meal_id, record in meals_by_id.items()
        ]
    }

    if unfinished_by_id:
        context["unfinished_meals"] = [
            {
                "meal_id": meal_id,
                "date": record["meal_date"].isoformat(),
                "type": record["meal_type"],
                "description": record["description"]
            }
            for meal_id, record in unfinished_by_id.items()
        ]

    return context, storage_by_id, meals_by_id, unfinished_by_id

def validate_clarifications(clarifications, *, storage_by_id: dict, meals_by_id: dict) -> None:

    for answer in clarifications:

        if answer.selected_storage_id is not None and str(answer.selected_storage_id) not in storage_by_id:
            raise HTTPException(
                status_code = 409,
                detail = "A selected food record is no longer available in this household. Please revise your update."
            )

        if answer.selected_meal_id is not None and str(answer.selected_meal_id) not in meals_by_id:
            raise HTTPException(
                status_code = 409,
                detail = "A selected meal is no longer in this household's upcoming plan. Please revise your update."
            )

def validate_interpretation_records(interpretation: UpdateInterpretation, *, storage_by_id: dict, meals_by_id: dict, unfinished_by_id: dict) -> None:

    for change in interpretation.changes:

        allowed_meals = {**meals_by_id, **unfinished_by_id} if change.action == "complete_meal" else meals_by_id

        if hasattr(change, "storage_id") and str(change.storage_id) not in storage_by_id:
            raise HTTPException(
                status_code = 502,
                detail = "The suggested food record was not in the supplied household context."
            )

        if hasattr(change, "meal_id") and str(change.meal_id) not in allowed_meals:
            raise HTTPException(
                status_code = 502,
                detail = "The suggested meal was not in the supplied household context."
            )
