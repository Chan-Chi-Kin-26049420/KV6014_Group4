from uuid import UUID

from asyncpg import Connection, Record

# Create

async def create_user(
    connection: Connection,
    *,
    email: str,
    display_name: str,
    password_hash: str,
    is_active: bool = True,
    is_superuser: bool = False,
    is_verified: bool = False
) -> Record:

    return await connection.fetchrow(
        """
        INSERT INTO users (email, display_name, password_hash, is_active, is_superuser, is_verified)
        VALUES ($1, $2, $3, $4, $5, $6)
        RETURNING *
        """,
        email,
        display_name,
        password_hash,
        is_active,
        is_superuser,
        is_verified
    )

# Read

async def get_user_by_id(
    connection: Connection,
    user_id: UUID
) -> Record | None:

    return await connection.fetchrow(
        """
        SELECT *
        FROM users
        WHERE user_id = $1
        """,
        user_id
    )

async def get_user_by_email(
    connection: Connection,
    email: str
) -> Record | None:

    return await connection.fetchrow(
        """
        SELECT *
        FROM users
        WHERE email = $1
        """,
        email
    )

# Update

async def update_user(
    connection: Connection,
    *,
    user_id: UUID,
    updates: dict[str, object]
) -> Record | None:

    allowed_fields = {
        "email",
        "display_name",
        "password_hash",
        "is_active",
        "is_superuser",
        "is_verified"
    }
    
    # Raise an error if unsupported fields or no fields are provided

    if not updates.keys() <= allowed_fields:
        raise ValueError("Unsupported update field")

    if not updates:
        raise ValueError("No fields provided for update")

    fields = []
    values = []

    for position, (field, value) in enumerate(updates.items(), start = 2):
        fields.append(f"{field} = ${position}")
        values.append(value)

    fields.append("updated_at = CURRENT_TIMESTAMP")

    return await connection.fetchrow(
        f"""
        UPDATE users
        SET {", ".join(fields)}
        WHERE user_id = $1
        RETURNING *
        """,
        user_id,
        *values
    )
