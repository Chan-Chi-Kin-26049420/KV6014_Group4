BEGIN;

CREATE TABLE notifications (

    notification_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    household_id UUID REFERENCES households (household_id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES users (user_id) ON DELETE CASCADE,
    notification_type TEXT NOT NULL,
    meal_change_id UUID REFERENCES meal_changes (meal_change_id) ON DELETE CASCADE,
    invitation_id UUID REFERENCES household_invitations (invitation_id) ON DELETE CASCADE,
    details JSONB NOT NULL DEFAULT '{}',
    read_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),

    CONSTRAINT check_notification_type
        CHECK (notification_type IN ('MEAL_CHANGED', 'INVITATION', 'FAILED_LOGINS')),

    CONSTRAINT check_meal_notification
        CHECK ((notification_type = 'MEAL_CHANGED') = (meal_change_id IS NOT NULL AND household_id IS NOT NULL)),

    CONSTRAINT check_invitation_notification
        CHECK ((notification_type = 'INVITATION') = (invitation_id IS NOT NULL AND household_id IS NOT NULL))

);

CREATE INDEX index_notifications_user ON notifications (user_id, created_at DESC);

CREATE TABLE notification_preferences (

    user_id UUID NOT NULL REFERENCES users (user_id) ON DELETE CASCADE,
    notification_type TEXT NOT NULL,
    enabled BOOLEAN NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (user_id, notification_type),

    CONSTRAINT check_notification_preference_type
        CHECK (notification_type IN ('MEAL_CHANGED', 'INVITATION', 'FAILED_LOGINS'))

);

COMMIT;
