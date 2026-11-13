from datetime import date
from uuid import UUID

from asyncpg import Connection, Record

# Create

async def create_meal(
    connection: Connection,
    *,
    household_id: UUID,
    meal_date: date,
    meal_type: str,
    description: str,
    recipe_id: UUID | None = None,
    remarks: str | None = None
) -> Record:

    return await connection.fetchrow(
        """
        INSERT INTO meals (household_id, recipe_id, meal_date, meal_type, 
            description, remarks)
        VALUES ($1, $2, $3, $4, $5, $6)
        RETURNING *
        """,
        household_id,
        recipe_id,
        meal_date,
        meal_type,
        description,
        remarks
    )

# Read

async def get_meals_by_household_id(
    connection: Connection,
    household_id: UUID
) -> list[Record]:

    return await connection.fetch(
        """
        SELECT
            meals.*,
            (
                SELECT COUNT(*)
                FROM meal_attendance
                WHERE meal_attendance.meal_id = meals.meal_id AND attendance_status = 'ATTENDING'
            ) AS attending_count
        FROM meals
        WHERE household_id = $1
        ORDER BY meal_date, created_at, meal_id
        """,
        household_id
    )

async def get_meal_by_id(
    connection: Connection,
    *,
    household_id: UUID,
    meal_id: UUID
) -> Record | None:

    return await connection.fetchrow(
        """
        SELECT *
        FROM meals
        WHERE household_id = $1
          AND meal_id = $2
        """,
        household_id,
        meal_id
    )

# Pessimistic locking for update
async def get_meal_by_id_for_update(
    connection: Connection,
    *,
    household_id: UUID,
    meal_id: UUID
) -> Record | None:

    return await connection.fetchrow(
        """
        SELECT *
        FROM meals
        WHERE household_id = $1 AND meal_id = $2
        FOR NO KEY UPDATE
        """,
        household_id,
        meal_id
    )

# Update

async def update_meal_recipe(
    connection: Connection,
    *,
    household_id: UUID,
    meal_id: UUID,
    recipe_id: UUID
) -> Record | None:

    return await connection.fetchrow(
        """
        UPDATE meals
        SET recipe_id = $3, updated_at = CURRENT_TIMESTAMP
        WHERE household_id = $1 AND meal_id = $2
        RETURNING *
        """,
        household_id,
        meal_id,
        recipe_id
    )

async def update_meal_details(
    connection: Connection,
    *,
    household_id: UUID,
    meal_id: UUID,
    meal_date: date,
    meal_type: str,
    description: str,
    remarks: str | None
) -> Record | None:

    return await connection.fetchrow(
        """
        UPDATE meals
        SET meal_date = $3, meal_type = $4, description = $5, remarks = $6, updated_at = CURRENT_TIMESTAMP
        WHERE household_id = $1 AND meal_id = $2
        RETURNING *
        """,
        household_id,
        meal_id,
        meal_date,
        meal_type,
        description,
        remarks
    )

async def update_meal_status(
    connection: Connection,
    *,
    household_id: UUID,
    meal_id: UUID,
    status: str
) -> Record | None:

    return await connection.fetchrow(
        """
        UPDATE meals
        SET status = $3, updated_at = CURRENT_TIMESTAMP
        WHERE household_id = $1 AND meal_id = $2
        RETURNING *
        """,
        household_id,
        meal_id,
        status
    )
