from datetime import datetime
from ipaddress import IPv4Address, IPv6Address
from typing import Literal
from uuid import UUID

from asyncpg import Connection

# Create

async def create_login_attempt(
    connection: Connection,
    *,
    attempted_email: str,
    ip_address: IPv4Address | IPv6Address | None,
    outcome: Literal["SUCCESS", "FAILED", "THROTTLED"],
    user_id: UUID | None = None
) -> None:

    await connection.execute(
        """
        INSERT INTO login_attempts (user_id, attempted_email, ip_address, outcome)
        VALUES ($1, $2, $3, $4)
        """,
        user_id,
        attempted_email,
        ip_address,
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
        """,
        attempted_email,
        cutoff
    )
