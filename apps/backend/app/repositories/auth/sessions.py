from datetime import datetime
from uuid import UUID

from asyncpg import Connection, Record

# Create

async def create_session(
    connection: Connection,
    *,
    user_id: UUID,
    token_hash: str,
    expires_at: datetime
) -> Record:

    return await connection.fetchrow(
        """
        INSERT INTO user_sessions (user_id, token_hash, expires_at)
        VALUES ($1, $2, $3)
        RETURNING session_id, user_id, created_at
        """,
        user_id,
        token_hash,
        expires_at
    )

# Read

async def get_active_session(
    connection: Connection,
    token_hash: str
) -> Record | None:

    return await connection.fetchrow(
        """
        SELECT session_id, user_id, created_at, expires_at
        FROM user_sessions
        WHERE token_hash = $1 AND expires_at > CURRENT_TIMESTAMP AND revoked_at IS NULL 
        """,
        token_hash
    )

# Update

async def revoke_session(
    connection: Connection,
    session_id: UUID
) -> bool:

    revoked_id = await connection.fetchval(
        """
        UPDATE user_sessions
        SET revoked_at = CURRENT_TIMESTAMP
        WHERE session_id = $1 AND revoked_at IS NULL
        RETURNING session_id
        """,
        session_id
    )

    return revoked_id is not None

# Sign out everywhere else, for example after the password changes
async def revoke_other_sessions(
    connection: Connection,
    *,
    user_id: UUID,
    keep_token_hash: str
) -> None:

    await connection.execute(
        """
        UPDATE user_sessions
        SET revoked_at = CURRENT_TIMESTAMP
        WHERE user_id = $1 AND token_hash <> $2 AND revoked_at IS NULL
        """,
        user_id,
        keep_token_hash
    )
