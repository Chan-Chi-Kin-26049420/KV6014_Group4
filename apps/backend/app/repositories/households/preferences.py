from uuid import UUID

from asyncpg import Connection, Record

# Read

async def get_food_preferences_by_user_id(
    connection: Connection,
    user_id: UUID
) -> Record | None:

    return await connection.fetchrow(
        """
        SELECT *
        FROM user_food_preferences
        WHERE user_id = $1
        """,
        user_id
    )

# Preferences of active members who share them with this household, owner first
async def get_shared_food_preferences_by_household_id(
    connection: Connection,
    household_id: UUID
) -> list[Record]:

    return await connection.fetch(
        """
        SELECT preferences.*, users.display_name AS user_name
        FROM household_memberships AS memberships
        JOIN user_food_preferences AS preferences ON preferences.user_id = memberships.user_id
        JOIN users ON users.user_id = memberships.user_id
        WHERE memberships.household_id = $1 AND memberships.status = 'ACTIVE'
          AND memberships.shares_food_preferences
        ORDER BY memberships.role = 'OWNER' DESC, memberships.created_at, memberships.user_id
        """,
        household_id
    )

# Update

# The upsert also creates the preferences when the user has none yet
async def upsert_food_preferences(
    connection: Connection,
    *,
    user_id: UUID,
    diets: list[str],
    allergies: list[str],
    avoids: list[str],
    notes: str | None
) -> Record:

    return await connection.fetchrow(
        """
        INSERT INTO user_food_preferences (user_id, diets, allergies, avoids, notes)
        VALUES ($1, $2, $3, $4, $5)
        ON CONFLICT (user_id)
        DO UPDATE SET
            diets = EXCLUDED.diets, allergies = EXCLUDED.allergies, avoids = EXCLUDED.avoids,
            notes = EXCLUDED.notes, updated_at = CURRENT_TIMESTAMP
        RETURNING *
        """,
        user_id,
        diets,
        allergies,
        avoids,
        notes
    )
