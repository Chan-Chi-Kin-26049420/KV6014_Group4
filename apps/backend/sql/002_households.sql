BEGIN;

CREATE TABLE households (

    household_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    display_name TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP

);

CREATE TABLE household_memberships (

    household_id UUID NOT NULL REFERENCES households (household_id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES users (user_id) ON DELETE CASCADE,
    role TEXT NOT NULL DEFAULT 'MEMBER',
    status TEXT NOT NULL DEFAULT 'ACTIVE',
    shares_food_preferences BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (household_id, user_id),

    CONSTRAINT limit_role_choices
        CHECK (role IN ('OWNER', 'MEMBER')),

    CONSTRAINT limit_status_choices
        CHECK (status IN ('ACTIVE', 'INACTIVE'))

);

CREATE TABLE household_invitations (

    invitation_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    household_id UUID NOT NULL REFERENCES households (household_id) ON DELETE CASCADE,
    inviter_id UUID NOT NULL,
    invitee_id UUID NOT NULL REFERENCES users (user_id) ON DELETE CASCADE,
    status TEXT NOT NULL DEFAULT 'PENDING',
    expires_at TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_household_invitations_inviter
        FOREIGN KEY (household_id, inviter_id)
        REFERENCES household_memberships (household_id, user_id)
        ON DELETE CASCADE,

    CONSTRAINT limit_status_choices
        CHECK (status IN ('PENDING', 'ACCEPTED', 'DECLINED', 'REVOKED', 'EXPIRED'))

);

CREATE UNIQUE INDEX unique_pending_invitation
    ON household_invitations (household_id, invitee_id)
    WHERE status = 'PENDING';

COMMIT;