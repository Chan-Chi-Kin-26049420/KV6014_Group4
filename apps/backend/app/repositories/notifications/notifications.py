from uuid import UUID

from asyncpg import Connection, Record

# Create

async def create_meal_change_notifications(
    connection: Connection,
    *,
    household_id: UUID,
    meal_change_id: UUID,
    changed_by: UUID
) -> None:

    await connection.execute(
        """
        INSERT INTO notifications (user_id, household_id, notification_type, meal_change_id)
        SELECT membership.user_id, membership.household_id, 'MEAL_CHANGED', $2
        FROM household_memberships AS membership
        WHERE membership.household_id = $1 AND membership.status = 'ACTIVE' AND membership.user_id <> $3
            AND NOT EXISTS (
                SELECT 1
                FROM notification_preferences AS preference
                WHERE preference.user_id = membership.user_id
                    AND preference.notification_type = 'MEAL_CHANGED' AND NOT preference.enabled
            )
        """,
        household_id,
        meal_change_id,
        changed_by
    )

async def create_invitation_notification(
    connection: Connection,
    *,
    household_id: UUID,
    invitation_id: UUID,
    user_id: UUID
) -> None:

    await connection.execute(
        """
        INSERT INTO notifications (user_id, household_id, notification_type, invitation_id)
        VALUES ($1, $2, 'INVITATION', $3)
        """,
        user_id,
        household_id,
        invitation_id
    )

async def create_failed_logins_notification(
    connection: Connection,
    *,
    user_id: UUID,
    details: str
) -> None:

    await connection.execute(
        """
        INSERT INTO notifications (user_id, notification_type, details)
        VALUES ($1, 'FAILED_LOGINS', $2::jsonb)
        """,
        user_id,
        details
    )

# Read

async def get_notifications_by_user_id(
    connection: Connection,
    *,
    user_id: UUID,
    limit: int
) -> list[Record]:

    return await connection.fetch(
        """
        SELECT notifications.notification_id, notifications.notification_type, notifications.household_id,
            notifications.details, notifications.read_at, notifications.created_at,
            households.display_name AS household_name,
            changes.meal_id, changes.change_type, changes.details AS change_details,
            changer.display_name AS changed_by_name,
            meals.description AS meal_description, meals.meal_date, meals.meal_type,
            inviter.display_name AS invited_by_name
        FROM notifications
        LEFT JOIN households ON households.household_id = notifications.household_id
        LEFT JOIN meal_changes AS changes ON changes.meal_change_id = notifications.meal_change_id
        LEFT JOIN users AS changer ON changer.user_id = changes.user_id
        LEFT JOIN meals ON meals.household_id = changes.household_id AND meals.meal_id = changes.meal_id
        LEFT JOIN household_invitations AS invitations ON invitations.invitation_id = notifications.invitation_id
        LEFT JOIN users AS inviter ON inviter.user_id = invitations.inviter_id
        WHERE notifications.user_id = $1
        AND 
        CASE
            WHEN notifications.notification_type = 'INVITATION' THEN invitations.status = 'PENDING'
                AND invitations.expires_at > CURRENT_TIMESTAMP
            ELSE notifications.household_id IS NULL OR EXISTS (
                SELECT 1 FROM household_memberships AS membership
                WHERE membership.household_id = notifications.household_id
                    AND membership.user_id = $1 AND membership.status = 'ACTIVE'
            )
        END
        ORDER BY notifications.created_at DESC, notifications.notification_id
        LIMIT $2
        """,
        user_id,
        limit
    )

async def count_unread_notifications(
    connection: Connection,
    *,
    user_id: UUID
) -> int:

    return await connection.fetchval(
        """
        SELECT COUNT(*)
        FROM notifications
        WHERE user_id = $1 AND read_at IS NULL
        AND 
        CASE
            WHEN notification_type = 'INVITATION' THEN EXISTS (
                SELECT 1 FROM household_invitations AS invitations
                WHERE invitations.invitation_id = notifications.invitation_id
                    AND invitations.status = 'PENDING' AND invitations.expires_at > CURRENT_TIMESTAMP
            )
            ELSE household_id IS NULL OR EXISTS (
                SELECT 1 FROM household_memberships AS membership
                WHERE membership.household_id = notifications.household_id
                    AND membership.user_id = $1 AND membership.status = 'ACTIVE'
            )
        END
        """,
        user_id
    )

async def get_notification_preferences_by_user_id(
    connection: Connection,
    user_id: UUID
) -> list[Record]:

    return await connection.fetch(
        """
        SELECT notification_type, enabled
        FROM notification_preferences
        WHERE user_id = $1
        """,
        user_id
    )

# Update

async def update_notification_preference(
    connection: Connection,
    *,
    user_id: UUID,
    notification_type: str,
    enabled: bool
) -> None:

    await connection.execute(
        """
        INSERT INTO notification_preferences (user_id, notification_type, enabled)
        VALUES ($1, $2, $3)
        ON CONFLICT (user_id, notification_type)
        DO UPDATE SET enabled = EXCLUDED.enabled, updated_at = CURRENT_TIMESTAMP
        """,
        user_id,
        notification_type,
        enabled
    )

async def update_notifications_read(
    connection: Connection,
    *,
    user_id: UUID,
    notification_ids: list[UUID]
) -> int:

    result = await connection.execute(
        """
        UPDATE notifications
        SET read_at = clock_timestamp()
        WHERE user_id = $1 AND notification_id = ANY($2::uuid[]) AND read_at IS NULL
        """,
        user_id,
        notification_ids
    )

    return int(result.split()[-1])
