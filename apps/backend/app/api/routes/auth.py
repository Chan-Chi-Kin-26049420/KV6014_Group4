from fastapi import APIRouter

from app.auth.backend import auth_backend, fastapi_users
from app.schemas.auth import RegisterRequest
from app.schemas.users import UserResponse

router = APIRouter(
    prefix = "/auth",
    tags = ["Auth"]
)

""" Using default routers from fastapi_users """

router.include_router(
    fastapi_users.get_register_router(
        UserResponse,
        RegisterRequest
    )
)

router.include_router(
    fastapi_users.get_auth_router(auth_backend)
)