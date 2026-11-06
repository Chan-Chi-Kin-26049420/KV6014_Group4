import logging
import secrets
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

from fastapi import HTTPException, Request, status
from fastapi_users import exceptions
from fastapi_users.authentication import Strategy
from httpx_oauth.clients.github import GitHubOAuth2
from httpx_oauth.exceptions import HTTPXOAuthError
from httpx_oauth.oauth2 import BaseOAuth2

from app.auth.backend import auth_backend
from app.auth.manager import UserManager
from app.core.config import Settings
from app.core.security import hash_session_token
from app.repositories.auth import oauth_login_codes

logger = logging.getLogger(__name__)

# The browser sends the app back here with a one-time code
APP_RETURN_URL = "foodplan://login"
STATE_COOKIE_NAME = "foodplan_github_state"
STATE_LIFETIME_SECONDS = 600
CODE_LIFETIME = timedelta(minutes = 5)

# Read-only access to the profile and email addresses
SCOPES = ["read:user", "user:email"]

# Read

def get_github_client(request: Request) -> BaseOAuth2 | None:
    """ The GitHub client, or None when GitHub sign-in is not set up """

    settings: Settings = request.app.state.settings

    if not settings.github_sign_in_enabled:
        return None

    return GitHubOAuth2(settings.github_client_id, settings.github_client_secret.get_secret_value().strip(), scopes = SCOPES)

def get_app_return_url(**params: str) -> str:

    return f"{APP_RETURN_URL}?{urlencode(params)}"

async def get_github_authorization_url(client: BaseOAuth2, *, settings: Settings) -> tuple[str, str]:
    """ Where to send the browser, and the state to keep in a cookie in that browser """

    state = secrets.token_urlsafe(32)
    url = await client.get_authorization_url(settings.github_redirect_url, state)

    return url, state

# Only the primary email, and only if GitHub has verified it, since accounts are linked by email
async def get_verified_account(client: BaseOAuth2, token: str) -> tuple[str, str | None]:

    profile = await client.get_profile(token)
    emails = await client.get_emails(token)

    for entry in emails:
        if entry.get("primary") and entry.get("verified"):
            return str(profile["id"]), entry["email"]

    return str(profile["id"]), None

# Create

async def create_github_login_code(
    client: BaseOAuth2,
    *,
    settings: Settings,
    user_manager: UserManager,
    code: str,
    state: str,
    state_cookie: str | None
) -> str:
    """ Finish signing in with GitHub and return the app address with a one-time code or an error """

    if not state_cookie or not secrets.compare_digest(state_cookie, state):
        return get_app_return_url(error = "Signing in with GitHub could not be checked. Please try again.")

    try:

        token = await client.get_access_token(code, settings.github_redirect_url)
        account_id, account_email = await get_verified_account(client, token["access_token"])

    except HTTPXOAuthError:

        logger.warning("GitHub sign-in failed at GitHub")
        return get_app_return_url(error = "GitHub did not confirm the sign-in. Please try again.")

    if not account_email:
        return get_app_return_url(error = "Your GitHub account has no verified email address FoodPlan can use.")

    try:

        # A GitHub account with the email of an existing account signs in to that account
        user = await user_manager.oauth_callback(
            client.name,
            token["access_token"],
            account_id,
            account_email,
            token.get("expires_at"),
            token.get("refresh_token"),
            associate_by_email = True,
            is_verified_by_default = True
        )

    except exceptions.UserAlreadyExists:

        return get_app_return_url(error = "This GitHub account could not be linked. Sign in with your password instead.")

    if not user.is_active:
        return get_app_return_url(error = "This account is not active.")

    login_code = secrets.token_urlsafe(32)

    await oauth_login_codes.create_oauth_login_code(
        user_manager.connection,
        code_hash = hash_session_token(login_code),
        user_id = user.user_id,
        expires_at = datetime.now(timezone.utc) + CODE_LIFETIME
    )

    return get_app_return_url(code = login_code)

async def create_github_session(*, user_manager: UserManager, strategy: Strategy, code: str):
    """ Swap the one-time code for a session; each code works once, for five minutes """

    connection = user_manager.connection

    async with connection.transaction():

        record = await oauth_login_codes.get_oauth_login_code_for_update(connection, hash_session_token(code))

        if record is None:
            raise HTTPException(
                status_code = status.HTTP_400_BAD_REQUEST,
                detail = "This GitHub sign-in has expired. Please try again."
            )

        await oauth_login_codes.update_oauth_login_code_used(connection, record["code_hash"])

        user = await user_manager.get(record["user_id"])

        if not user.is_active:
            raise HTTPException(
                status_code = status.HTTP_400_BAD_REQUEST,
                detail = "This account is not active."
            )

        return await auth_backend.login(strategy, user)
