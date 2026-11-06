BEGIN;

CREATE TABLE users (

    user_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email TEXT NOT NULL UNIQUE,
    display_name TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    is_superuser BOOLEAN NOT NULL DEFAULT FALSE,
    is_verified BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP

);

CREATE TABLE oauth_accounts (

    oauth_account_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users (user_id) ON DELETE CASCADE,
    oauth_name TEXT NOT NULL,
    account_id TEXT NOT NULL,
    account_email TEXT NOT NULL,
    access_token TEXT NOT NULL,
    expires_at BIGINT,
    refresh_token TEXT,

    CONSTRAINT unique_oauth_account
        UNIQUE (oauth_name, account_id)

);

CREATE TABLE login_attempts (

    attempt_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users (user_id) ON DELETE SET NULL,
    attempted_email TEXT,
    outcome TEXT NOT NULL,
    attempted_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT limit_outcome_choices
        CHECK (outcome IN ('SUCCESS', 'FAILED', 'THROTTLED'))

);

CREATE INDEX index_login_attempts_email ON login_attempts (attempted_email, attempted_at);

CREATE TABLE oauth_login_codes (

    code_hash TEXT PRIMARY KEY,
    user_id UUID NOT NULL REFERENCES users (user_id) ON DELETE CASCADE,
    expires_at TIMESTAMPTZ NOT NULL,
    used_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP

);

CREATE TABLE user_sessions (

    session_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users (user_id) ON DELETE CASCADE,
    token_hash TEXT NOT NULL UNIQUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMPTZ NOT NULL,
    revoked_at TIMESTAMPTZ

);

CREATE TABLE user_food_preferences (

    user_id UUID PRIMARY KEY REFERENCES users (user_id) ON DELETE CASCADE,
    diets TEXT[] NOT NULL DEFAULT '{}',
    allergies TEXT[] NOT NULL DEFAULT '{}',
    avoids TEXT[] NOT NULL DEFAULT '{}',
    notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT check_food_preference_diets
        CHECK (diets <@ ARRAY['VEGETARIAN', 'VEGAN', 'WEIGHT_LOSS', 'DIGEST_FRIENDLY', 'LOW_SUGAR', 'LOW_SALT']::TEXT[])

);

COMMIT;