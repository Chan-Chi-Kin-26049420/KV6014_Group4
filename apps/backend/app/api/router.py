from fastapi import APIRouter

from app.api.routes import health, auth, users

""" Collect and register the application's API routers. """

api_router = APIRouter()

routers = [
    health.router,
    auth.router,
    users.router
]

for router in routers:
    api_router.include_router(router)