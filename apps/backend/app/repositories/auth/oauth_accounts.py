from uuid import UUID

from asyncpg import Connection, Record

# Create

async def create_oauth_account(
    connection: Connection,
    *,
    user_id: UUID,
    oauth_name: str,
    account_id: str,
    account_email: str,
    access_token: str,
    expires_at: int | None = None,
    refresh_token: str | None = None
) -> Record:

    return await connection.fetchrow(
        """
        INSERT INTO oauth_accounts (user_id, oauth_name, account_id, account_email, access_token, expires_at, refresh_token)
        VALUES ($1, $2, $3, $4, $5, $6, $7)
        RETURNING *
        """,
        user_id,
        oauth_name,
        account_id,
        account_email,
        access_token,
        expires_at,
        refresh_token
    )

# Read

async def get_oauth_account_by_identity(
    connection: Connection,
    *,
    oauth_name: str,
    account_id: str
) -> Record | None:

    return await connection.fetchrow(
        """
        SELECT *
        FROM oauth_accounts
        WHERE oauth_name = $1 AND account_id = $2
        """,
        oauth_name,
        account_id
    )

async def get_oauth_accounts_by_user_id(
    connection: Connection,
    user_id: UUID
) -> list[Record]:

    return await connection.fetch(
        """
        SELECT *
        FROM oauth_accounts
        WHERE user_id = $1
        ORDER BY oauth_name, account_id
        """,
        user_id
    )

# Update

async def update_oauth_account(
    connection: Connection,
    *,
    oauth_account_id: UUID,
    user_id: UUID,
    updates: dict[str, object]
) -> Record | None:

    allowed_fields = {
        "oauth_name",
        "account_id",
        "account_email",
        "access_token",
        "expires_at",
        "refresh_token"
    }

    # Raise an error if unsupported fields or no fields are provided

    if not updates.keys() <= allowed_fields:
        raise ValueError("Unsupported update field")

    if not updates:
        raise ValueError("No fields provided for update")

    fields = []
    values = []

    for position, (field, value) in enumerate(updates.items(), start = 3):
        fields.append(f"{field} = ${position}")
        values.append(value)

    return await connection.fetchrow(
        f"""
        UPDATE oauth_accounts
        SET {", ".join(fields)}
        WHERE oauth_account_id = $1 AND user_id = $2
        RETURNING *
        """,
        oauth_account_id,
        user_id,
        *values
    )
