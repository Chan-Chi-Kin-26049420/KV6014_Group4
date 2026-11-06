from datetime import datetime
from uuid import UUID

from asyncpg import Connection, Record

# Create

async def create_oauth_login_code(
    connection: Connection,
    *,
    code_hash: str,
    user_id: UUID,
    expires_at: datetime
) -> None:

    await connection.execute(
        """
        INSERT INTO oauth_login_codes (code_hash, user_id, expires_at)
        VALUES ($1, $2, $3)
        """,
        code_hash,
        user_id,
        expires_at
    )

# Read

# Only a code that is unused and still valid; locked so it can be used once
async def get_oauth_login_code_for_update(
    connection: Connection,
    code_hash: str
) -> Record | None:

    return await connection.fetchrow(
        """
        SELECT *
        FROM oauth_login_codes
        WHERE code_hash = $1 AND used_at IS NULL AND expires_at > CURRENT_TIMESTAMP
        FOR UPDATE
        """,
        code_hash
    )

# Update

async def update_oauth_login_code_used(
    connection: Connection,
    code_hash: str
) -> None:

    await connection.execute(
        """
        UPDATE oauth_login_codes
        SET used_at = CURRENT_TIMESTAMP
        WHERE code_hash = $1
        """,
        code_hash
    )
