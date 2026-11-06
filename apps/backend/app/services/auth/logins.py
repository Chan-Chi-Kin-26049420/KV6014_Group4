import logging
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from fastapi_users.authentication import Strategy
from fastapi_users.router.common import ErrorCode

from app.auth.backend import auth_backend
from app.auth.manager import UserManager
from app.repositories.auth import login_attempts, users
from app.services.notifications.notifications import create_failed_logins_notification, is_notification_enabled

logger = logging.getLogger(__name__)

# After this many wrong passwords in the window, the email is blocked until the window passes
FAILED_LOGIN_LIMIT = 5
BLOCK_MINUTES = 15

# Create

async def create_login_session(
    *,
    credentials: OAuth2PasswordRequestForm,
    user_manager: UserManager,
    strategy: Strategy
):
    """ Sign in with email and password, recording every attempt and blocking repeated failures """

    connection = user_manager.connection
    email = credentials.username.strip().lower()
    account = await users.get_user_by_email(connection, email)
    user_id = account["user_id"] if account else None

    failed = await count_recent_failures(connection, email)

    if failed >= FAILED_LOGIN_LIMIT:

        await login_attempts.create_login_attempt(connection, attempted_email = email, outcome = "THROTTLED", user_id = user_id)
        logger.warning("Sign-in blocked after repeated failures")

        raise HTTPException(
            status_code = status.HTTP_429_TOO_MANY_REQUESTS,
            detail = f"Too many failed sign-ins. Try again in {BLOCK_MINUTES} minutes.",
            headers = {"Retry-After": str(BLOCK_MINUTES * 60)}
        )

    user = await user_manager.authenticate(credentials)

    if user is None or not user.is_active:

        await login_attempts.create_login_attempt(connection, attempted_email = email, outcome = "FAILED", user_id = user_id)

        # The owner is told once, when the limit is reached
        if failed + 1 == FAILED_LOGIN_LIMIT and account is not None:

            logger.warning("Sign-in limit reached for an account")

            if await is_notification_enabled(connection, user_id = user_id, notification_type = "FAILED_LOGINS"):
                await create_failed_logins_notification(connection, user_id = user_id, failed_count = FAILED_LOGIN_LIMIT, blocked_minutes = BLOCK_MINUTES)

        raise HTTPException(
            status_code = status.HTTP_400_BAD_REQUEST,
            detail = ErrorCode.LOGIN_BAD_CREDENTIALS
        )

    await login_attempts.create_login_attempt(connection, attempted_email = email, outcome = "SUCCESS", user_id = user.user_id)

    return await auth_backend.login(strategy, user)

async def count_recent_failures(connection, email: str) -> int:

    return await login_attempts.count_failed_attempts(
        connection,
        attempted_email = email,
        cutoff = datetime.now(timezone.utc) - timedelta(minutes = BLOCK_MINUTES)
    )
