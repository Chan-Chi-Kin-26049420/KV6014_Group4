from uuid import UUID

from asyncpg import Connection, Record
from fastapi import HTTPException

from app.repositories.households import households, memberships, preferences
from app.repositories.meals import attendance
from app.schemas.households.preferences import FoodPreferencesUpdate
from app.services.households.access import HouseholdAccess

# Read

def food_name_words(name: str) -> set[str]:
    """ Words of a food name in a simple singular form, so "Peanuts" matches "Peanut butter" """

    words = set()

    for word in name.casefold().replace("-", " ").split():

        if word.endswith("ies") and len(word) > 4:
            word = word[:-3] + "y"
        elif word.endswith("oes") and len(word) > 4:
            word = word[:-2]
        elif word.endswith("s") and not word.endswith("ss") and len(word) > 3:
            word = word[:-1]

        words.add(word)

    return words

def is_food_named(food_name: str, preference_name: str) -> bool:
    """ Whether a food is the one named in a preference: every word of the preference is in the food's name """

    wanted = food_name_words(preference_name)

    return bool(wanted) and wanted <= food_name_words(food_name)

async def get_my_food_preferences(
    connection: Connection,
    *,
    user_id: UUID
) -> dict:

    record = await preferences.get_food_preferences_by_user_id(connection, user_id)
    shared = [
        household["household_id"]
        for household in await households.get_active_households_by_user_id(connection, user_id)
        if household["shares_food_preferences"]
    ]

    return {
        "diets": list(record["diets"]) if record else [],
        "allergies": list(record["allergies"]) if record else [],
        "avoids": list(record["avoids"]) if record else [],
        "notes": record["notes"] if record else None,
        "shared_household_ids": shared
    }

async def get_shared_food_preferences(household: HouseholdAccess) -> list[Record]:

    return await preferences.get_shared_food_preferences_by_household_id(household.connection, household.household_id)

async def get_food_preferences_for_meal(
    household: HouseholdAccess,
    *,
    meal_id: UUID | None
) -> list[Record]:
    """ Shared preferences of everyone who may eat the meal: all but those who said they are not eating at home """

    shared = await get_shared_food_preferences(household)

    if meal_id is None:
        return shared

    away = {
        response["user_id"]
        for response in await attendance.get_meal_attendance_by_meal_id(household.connection, household_id = household.household_id, meal_id = meal_id)
        if response["attendance_status"] == "NOT_ATTENDING"
    }

    return [record for record in shared if record["user_id"] not in away]

# Update

async def update_my_food_preferences(
    connection: Connection,
    *,
    user_id: UUID,
    data: FoodPreferencesUpdate
) -> dict:
    """ Replace my preferences and the households that can see them, in one transaction """

    async with connection.transaction():

        mine = {household["household_id"] for household in await households.get_active_households_by_user_id(connection, user_id)}

        if not set(data.shared_household_ids) <= mine:
            raise HTTPException(
                status_code = 404,
                detail = "Household not found"
            )

        await preferences.upsert_food_preferences(
            connection,
            user_id = user_id,
            diets = data.diets,
            allergies = data.allergies,
            avoids = data.avoids,
            notes = data.notes
        )
        await memberships.update_food_preference_sharing(
            connection,
            user_id = user_id,
            household_ids = data.shared_household_ids
        )

        return await get_my_food_preferences(connection, user_id = user_id)
