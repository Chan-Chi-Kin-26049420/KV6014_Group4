from datetime import date
from uuid import UUID

from asyncpg import Connection, Record

# A plan with who made it and how many of its items there are and were bought
PLAN_COLUMNS = """
    plans.*,
    creators.display_name AS created_by_name,
    (SELECT COUNT(*) FROM shopping_items AS items
        WHERE items.household_id = plans.household_id AND items.plan_id = plans.plan_id
            AND items.planned_quantity IS NOT NULL) AS item_count,
    (SELECT COUNT(*) FROM shopping_items AS items
        WHERE items.household_id = plans.household_id AND items.plan_id = plans.plan_id
            AND items.status = 'BOUGHT') AS bought_count
"""

PLAN_JOINS = """
    LEFT JOIN users AS creators ON creators.user_id = plans.created_by
"""

# Create

async def create_shopping_plan(
    connection: Connection,
    *,
    household_id: UUID,
    name: str,
    shop_date: date | None,
    created_by: UUID
) -> Record:

    return await connection.fetchrow(
        f"""
        WITH plans AS (
            INSERT INTO shopping_plans (household_id, name, shop_date, created_by)
            VALUES ($1, $2, $3, $4)
            RETURNING *
        )
        SELECT {PLAN_COLUMNS}
        FROM plans
        {PLAN_JOINS}
        """,
        household_id,
        name,
        shop_date,
        created_by
    )

# Read

async def get_shopping_plan_by_id(
    connection: Connection,
    *,
    household_id: UUID,
    plan_id: UUID
) -> Record | None:

    return await connection.fetchrow(
        f"""
        SELECT {PLAN_COLUMNS}
        FROM shopping_plans AS plans
        {PLAN_JOINS}
        WHERE plans.household_id = $1 AND plans.plan_id = $2
        """,
        household_id,
        plan_id
    )

async def get_shopping_plan_for_update(
    connection: Connection,
    *,
    household_id: UUID,
    plan_id: UUID
) -> Record | None:

    return await connection.fetchrow(
        """
        SELECT *
        FROM shopping_plans
        WHERE household_id = $1 AND plan_id = $2
        FOR UPDATE
        """,
        household_id,
        plan_id
    )

async def get_shopping_plans_by_household_id(
    connection: Connection,
    household_id: UUID
) -> list[Record]:

    return await connection.fetch(
        f"""
        SELECT {PLAN_COLUMNS}
        FROM shopping_plans AS plans
        {PLAN_JOINS}
        WHERE plans.household_id = $1
        ORDER BY
            plans.status = 'COMPLETED',
            CASE WHEN plans.status = 'OPEN' THEN plans.shop_date END NULLS LAST,
            plans.completed_at DESC NULLS LAST,
            plans.created_at DESC,
            plans.plan_id
        """,
        household_id
    )

# Update

async def update_shopping_plan(
    connection: Connection,
    *,
    household_id: UUID,
    plan_id: UUID,
    name: str,
    shop_date: date | None
) -> Record | None:

    return await connection.fetchrow(
        """
        UPDATE shopping_plans
        SET name = $3, shop_date = $4, updated_at = CURRENT_TIMESTAMP
        WHERE household_id = $1 AND plan_id = $2 AND status = 'OPEN'
        RETURNING *
        """,
        household_id,
        plan_id,
        name,
        shop_date
    )

async def complete_shopping_plan(
    connection: Connection,
    *,
    household_id: UUID,
    plan_id: UUID,
    completed_by: UUID
) -> Record | None:

    return await connection.fetchrow(
        """
        UPDATE shopping_plans
        SET status = 'COMPLETED', completed_by = $3, completed_at = CURRENT_TIMESTAMP,
            updated_at = CURRENT_TIMESTAMP
        WHERE household_id = $1 AND plan_id = $2 AND status = 'OPEN'
        RETURNING *
        """,
        household_id,
        plan_id,
        completed_by
    )

# Delete

async def delete_shopping_plan(
    connection: Connection,
    *,
    household_id: UUID,
    plan_id: UUID
) -> bool:

    result = await connection.execute(
        """
        DELETE FROM shopping_plans
        WHERE household_id = $1 AND plan_id = $2
        """,
        household_id,
        plan_id
    )

    return result == "DELETE 1"
