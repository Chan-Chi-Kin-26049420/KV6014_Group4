from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import RedirectResponse
from fastapi.security import OAuth2PasswordRequestForm
from fastapi_users.authentication import Strategy
from httpx_oauth.oauth2 import BaseOAuth2

from app.auth.backend import auth_backend, fastapi_users
from app.auth.dependencies import get_user_manager
from app.auth.manager import UserManager
from app.schemas.auth import AuthProviders, GitHubSessionCreate, RegisterRequest
from app.schemas.users import UserResponse
from app.services.auth import github, logins

router = APIRouter(
    prefix = "/auth",
    tags = ["Auth"]
)

UserManagerDependency = Annotated[UserManager, Depends(get_user_manager)]
StrategyDependency = Annotated[Strategy, Depends(auth_backend.get_strategy)]
GitHubClient = Annotated[BaseOAuth2 | None, Depends(github.get_github_client)]

# Registration from fastapi_users

router.include_router(
    fastapi_users.get_register_router(
        UserResponse,
        RegisterRequest
    )
)

# Sign in with email and password; repeated failures are blocked for a while
@router.post("/login")
async def login(
    credentials: Annotated[OAuth2PasswordRequestForm, Depends()],
    user_manager: UserManagerDependency,
    strategy: StrategyDependency
):

    return await logins.create_login_session(
        credentials = credentials,
        user_manager = user_manager,
        strategy = strategy
    )

@router.post("/logout")
async def logout(
    user_token: Annotated[tuple, Depends(fastapi_users.authenticator.current_user_token(active = True))],
    strategy: StrategyDependency
):

    user, token = user_token
    return await auth_backend.logout(strategy, user, token)

@router.get("/providers", response_model = AuthProviders)
async def get_auth_providers(client: GitHubClient):

    return AuthProviders(github = client is not None)

# GitHub sign-in: the app opens this in the browser, GitHub returns to the callback,
# and the callback sends the browser back to the app with a one-time code

@router.get("/github/start", response_class = RedirectResponse, status_code = status.HTTP_302_FOUND)
async def start_github_sign_in(
    request: Request,
    client: GitHubClient
):

    if client is None:
        raise HTTPException(status_code = status.HTTP_404_NOT_FOUND, detail = "Signing in with GitHub is not set up")

    settings = request.app.state.settings
    url, state = await github.get_github_authorization_url(client, settings = settings)

    response = RedirectResponse(url, status_code = status.HTTP_302_FOUND)
    response.set_cookie(
        github.STATE_COOKIE_NAME,
        state,
        max_age = github.STATE_LIFETIME_SECONDS,
        path = "/auth/github",
        secure = settings.github_redirect_url.startswith("https://"),
        httponly = True,
        samesite = "lax"
    )

    return response

@router.get("/github/callback", response_class = RedirectResponse, status_code = status.HTTP_302_FOUND)
async def finish_github_sign_in(
    request: Request,
    client: GitHubClient,
    user_manager: UserManagerDependency,
    code: str = "",
    state: str = "",
    error: str = ""
):

    if client is None:
        raise HTTPException(status_code = status.HTTP_404_NOT_FOUND, detail = "Signing in with GitHub is not set up")

    if error or not code or not state:
        url = github.get_app_return_url(error = "Signing in with GitHub was cancelled.")
    else:
        url = await github.create_github_login_code(
            client,
            settings = request.app.state.settings,
            user_manager = user_manager,
            code = code,
            state = state,
            state_cookie = request.cookies.get(github.STATE_COOKIE_NAME)
        )

    response = RedirectResponse(url, status_code = status.HTTP_302_FOUND)
    response.delete_cookie(github.STATE_COOKIE_NAME, path = "/auth/github")

    return response

@router.post("/github/session")
async def create_github_session(
    data: GitHubSessionCreate,
    user_manager: UserManagerDependency,
    strategy: StrategyDependency
):

    return await github.create_github_session(
        user_manager = user_manager,
        strategy = strategy,
        code = data.code
    )
