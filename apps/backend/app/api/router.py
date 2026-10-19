from fastapi import APIRouter

from app.api.routes import health, auth
from app.api.routes import users, households
from app.api.routes import food, meals, recipes

""" Collect and register the application's API routers. """

api_router = APIRouter()

routers = [
    health.router,
    auth.router,
    users.router,
    households.router,
    food.router,
    meals.router,
    recipes.router
]

for router in routers:
    api_router.include_router(router)