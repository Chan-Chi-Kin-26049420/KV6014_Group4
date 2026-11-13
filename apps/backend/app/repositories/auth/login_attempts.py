from datetime import datetime
from typing import Literal
from uuid import UUID

from asyncpg import Connection

# Create

async def create_login_attempt(
    connection: Connection,
    *,
    attempted_email: str,
    outcome: Literal["SUCCESS", "FAILED", "THROTTLED"],
    user_id: UUID | None = None
) -> None:

    await connection.execute(
        """
        INSERT INTO login_attempts (user_id, attempted_email, outcome)
        VALUES ($1, $2, $3)
        """,
        user_id,
        attempted_email,
        outcome
    )

# Read

async def count_failed_attempts(
    connection: Connection,
    *,
    attempted_email: str,
    cutoff: datetime
) -> int:

    return await connection.fetchval(
        """
        SELECT COUNT(*)
        FROM login_attempts
        WHERE attempted_email = $1 AND outcome = 'FAILED' AND attempted_at >= $2
        AND attempted_at > COALESCE((
            SELECT MAX(attempted_at)
            FROM login_attempts
            WHERE attempted_email = $1 AND outcome = 'SUCCESS'
        ), '-infinity'::timestamptz)
        """,
        attempted_email,
        cutoff
    )
