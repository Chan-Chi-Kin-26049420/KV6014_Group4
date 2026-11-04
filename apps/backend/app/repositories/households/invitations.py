from datetime import datetime
from typing import Literal
from uuid import UUID

from asyncpg import Connection, Record

# Create

async def create_invitation(
    connection: Connection,
    *,
    household_id: UUID,
    inviter_id: UUID,
    invitee_id: UUID,
    expires_at: datetime
) -> Record:

    return await connection.fetchrow(
        """
        INSERT INTO household_invitations (household_id, inviter_id, invitee_id, expires_at)
        VALUES ($1, $2, $3, $4)
        RETURNING *
        """,
        household_id,
        inviter_id,
        invitee_id,
        expires_at
    )

# Read

async def get_invitation_by_id(
    connection: Connection,
    invitation_id: UUID
) -> Record | None:

    return await connection.fetchrow(
        """
        SELECT *
        FROM household_invitations
        WHERE invitation_id = $1
        """,
        invitation_id
    )

async def get_pending_invitations_by_invitee_id(
    connection: Connection,
    invitee_id: UUID
) -> list[Record]:

    return await connection.fetch(
        """
        SELECT invitations.*, households.display_name AS household_name
        FROM household_invitations AS invitations
        JOIN households ON households.household_id = invitations.household_id
        WHERE invitee_id = $1 AND status = 'PENDING' AND expires_at > CURRENT_TIMESTAMP
        ORDER BY invitations.created_at, invitation_id
        """,
        invitee_id
    )

# Invitations sent by a household, newest first; a pending invitation past its expiry reads as expired
async def get_invitations_by_household_id(
    connection: Connection,
    household_id: UUID
) -> list[Record]:

    return await connection.fetch(
        """
        SELECT invitations.invitation_id, invitations.household_id, invitations.inviter_id,
            invitations.invitee_id, invitations.expires_at, invitations.created_at, invitations.updated_at,
            CASE
                WHEN invitations.status = 'PENDING' AND invitations.expires_at <= CURRENT_TIMESTAMP THEN 'EXPIRED'
                ELSE invitations.status
            END AS status,
            invitee.email AS invitee_email,
            invitee.display_name AS invitee_name
        FROM household_invitations AS invitations
        JOIN users AS invitee ON invitee.user_id = invitations.invitee_id
        WHERE invitations.household_id = $1
        ORDER BY invitations.created_at DESC, invitations.invitation_id
        """,
        household_id
    )

async def get_invitation_for_update(
    connection: Connection,
    *,
    invitation_id: UUID,
    invitee_id: UUID
) -> Record | None:
    """Lock an invitation addressed to the authenticated user."""

    return await connection.fetchrow(
        """
        SELECT *, expires_at > CURRENT_TIMESTAMP AS is_valid
        FROM household_invitations
        WHERE invitation_id = $1 AND invitee_id = $2
        FOR UPDATE
        """,
        invitation_id,
        invitee_id
    )

# Update

async def update_invitation_status(
    connection: Connection,
    *,
    invitation_id: UUID,
    status: Literal["ACCEPTED", "DECLINED", "REVOKED", "EXPIRED"]
) -> Record | None:

    return await connection.fetchrow(
        """
        UPDATE household_invitations
        SET status = $2, updated_at = CURRENT_TIMESTAMP
        WHERE invitation_id = $1 AND status = 'PENDING'
        RETURNING *
        """,
        invitation_id,
        status
    )
