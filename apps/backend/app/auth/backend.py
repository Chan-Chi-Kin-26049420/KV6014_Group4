from uuid import UUID

from fastapi_users import FastAPIUsers
from fastapi_users.authentication import AuthenticationBackend, BearerTransport

from app.auth.dependencies import get_session_strategy, get_user_manager
from app.models.auth import User


# Configure Bearer token transport
bearer_transport = BearerTransport(
    tokenUrl = "auth/login"
)

# Combine the transport and session strategy
auth_backend = AuthenticationBackend(
    name = "session",
    transport = bearer_transport,
    get_strategy = get_session_strategy
)

fastapi_users = FastAPIUsers[User, UUID](
    get_user_manager,
    [auth_backend]
)

current_active_user = fastapi_users.current_user(
    active = True
)