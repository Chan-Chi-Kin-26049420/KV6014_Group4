from datetime import date
from uuid import UUID

from asyncpg import Connection, Record

# A wish with who asked and the meal it is for
SUGGESTION_COLUMNS = """
    suggestions.*,
    users.display_name AS user_name,
    meals.meal_date,
    meals.meal_type,
    meals.description AS meal_description
"""

SUGGESTION_JOINS = """
    JOIN users ON users.user_id = suggestions.user_id
    JOIN meals ON meals.household_id = suggestions.household_id AND meals.meal_id = suggestions.meal_id
"""

# Create

async def create_meal_suggestion(
    connection: Connection,
    *,
    household_id: UUID,
    meal_id: UUID,
    user_id: UUID,
    description: str,
    recipe_id: UUID | None
) -> Record:

    return await connection.fetchrow(
        f"""
        WITH suggestions AS (
            INSERT INTO meal_suggestions (household_id, meal_id, user_id, description, recipe_id)
            VALUES ($1, $2, $3, $4, $5)
            RETURNING *
        )
        SELECT {SUGGESTION_COLUMNS}
        FROM suggestions
        {SUGGESTION_JOINS}
        """,
        household_id,
        meal_id,
        user_id,
        description,
        recipe_id
    )

# Read

# Open wishes on planned meals from a date on, in meal order
async def get_open_meal_suggestions(
    connection: Connection,
    *,
    household_id: UUID,
    from_date: date
) -> list[Record]:

    return await connection.fetch(
        f"""
        SELECT {SUGGESTION_COLUMNS}
        FROM meal_suggestions AS suggestions
        {SUGGESTION_JOINS}
        WHERE suggestions.household_id = $1
            AND suggestions.status = 'OPEN'
            AND meals.status = 'PLANNED'
            AND meals.meal_date >= $2
        ORDER BY
            meals.meal_date,
            array_position(ARRAY['BREAKFAST', 'LUNCH', 'DINNER', 'SNACK'], meals.meal_type),
            suggestions.created_at,
            suggestions.suggestion_id
        """,
        household_id,
        from_date
    )

# Every wish for one meal, oldest first
async def get_meal_suggestions_by_meal_id(
    connection: Connection,
    *,
    household_id: UUID,
    meal_id: UUID
) -> list[Record]:

    return await connection.fetch(
        f"""
        SELECT {SUGGESTION_COLUMNS}
        FROM meal_suggestions AS suggestions
        {SUGGESTION_JOINS}
        WHERE suggestions.household_id = $1 AND suggestions.meal_id = $2
        ORDER BY suggestions.created_at, suggestions.suggestion_id
        """,
        household_id,
        meal_id
    )

async def get_meal_suggestion_by_id(
    connection: Connection,
    *,
    household_id: UUID,
    suggestion_id: UUID
) -> Record | None:

    return await connection.fetchrow(
        """
        SELECT *
        FROM meal_suggestions
        WHERE household_id = $1 AND suggestion_id = $2
        """,
        household_id,
        suggestion_id
    )

# Pessimistic locking for update
async def get_meal_suggestion_for_update(
    connection: Connection,
    *,
    household_id: UUID,
    suggestion_id: UUID
) -> Record | None:

    return await connection.fetchrow(
        """
        SELECT *
        FROM meal_suggestions
        WHERE household_id = $1 AND suggestion_id = $2
        FOR UPDATE
        """,
        household_id,
        suggestion_id
    )

# Update

async def update_meal_suggestion_status(
    connection: Connection,
    *,
    household_id: UUID,
    suggestion_id: UUID,
    status: str,
    recipe_id: UUID | None = None
) -> Record | None:

    return await connection.fetchrow(
        """
        UPDATE meal_suggestions
        SET status = $3, recipe_id = COALESCE($4, recipe_id), updated_at = CURRENT_TIMESTAMP
        WHERE household_id = $1 AND suggestion_id = $2
        RETURNING *
        """,
        household_id,
        suggestion_id,
        status,
        recipe_id
    )

async def decline_open_meal_suggestions_by_meal_id(
    connection: Connection,
    *,
    household_id: UUID,
    meal_id: UUID
) -> None:

    await connection.execute(
        """
        UPDATE meal_suggestions
        SET status = 'DECLINED', updated_at = CURRENT_TIMESTAMP
        WHERE household_id = $1 AND meal_id = $2 AND status = 'OPEN'
        """,
        household_id,
        meal_id
    )
