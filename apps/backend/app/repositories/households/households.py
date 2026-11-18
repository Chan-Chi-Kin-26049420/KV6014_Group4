from uuid import UUID

from asyncpg import Connection, Record

# Create

async def create_household(
    connection: Connection,
    display_name: str
) -> Record:

    return await connection.fetchrow(
        """
        INSERT INTO households (display_name)
        VALUES ($1)
        RETURNING *
        """,
        display_name
    )

# Read

async def get_household_by_id(
    connection: Connection,
    household_id: UUID
) -> Record | None:

    return await connection.fetchrow(
        """
        SELECT *
        FROM households
        WHERE household_id = $1
        """,
        household_id
    )

async def get_active_households_by_user_id(
    connection: Connection,
    user_id: UUID
) -> list[Record]:

    return await connection.fetch(
        """
        SELECT households.*, household_memberships.role, household_memberships.shares_food_preferences
        FROM households
        JOIN household_memberships
            ON household_memberships.household_id = households.household_id
        WHERE household_memberships.user_id = $1 AND household_memberships.status = 'ACTIVE'
        ORDER BY households.created_at, households.household_id
        """,
        user_id
    )

# Update

async def update_household_display_name(
    connection: Connection,
    *,
    household_id: UUID,
    display_name: str
) -> Record | None:

    return await connection.fetchrow(
        """
        UPDATE households
        SET display_name = $2, updated_at = CURRENT_TIMESTAMP
        WHERE household_id = $1
        RETURNING *
        """,
        household_id,
        display_name
    )

# Delete

async def delete_household(
    connection: Connection,
    household_id: UUID
) -> bool:

    statements = [
        "DELETE FROM food_allocations WHERE household_id = $1",
        "DELETE FROM food_history WHERE household_id = $1",
        "DELETE FROM food_conversions WHERE household_id = $1",
        "DELETE FROM shopping_items WHERE household_id = $1",
        "DELETE FROM meal_attendance WHERE household_id = $1",
        "DELETE FROM meal_suggestions WHERE household_id = $1",
        "DELETE FROM notifications WHERE household_id = $1",
        "DELETE FROM meal_changes WHERE household_id = $1",
        "DELETE FROM food_storage WHERE household_id = $1",
        "DELETE FROM recipe_ingredients WHERE household_id = $1",
        "DELETE FROM meals WHERE household_id = $1",
        "DELETE FROM recipes WHERE household_id = $1",
        "DELETE FROM shopping_plans WHERE household_id = $1",
        "DELETE FROM household_invitations WHERE household_id = $1",
        "DELETE FROM food_items WHERE scope_household_id = $1",
        "DELETE FROM household_memberships WHERE household_id = $1"
    ]

    for statement in statements:

        await connection.execute(statement, household_id)

    result = await connection.execute(
        "DELETE FROM households WHERE household_id = $1",
        household_id
    )

    return result == "DELETE 1"
