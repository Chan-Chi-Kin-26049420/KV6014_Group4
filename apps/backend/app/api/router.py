from fastapi import APIRouter

from app.api.routes import health, auth
from app.api.routes import users, households
from app.api.routes.food.router import router as food_router
from app.api.routes.meals.router import router as meal_router
from app.api.routes.meals import recipes

""" Collect and register the application's API routers. """

api_router = APIRouter()

routers = [
    health.router,
    auth.router,
    users.router,
    households.router,
    food_router,
    meal_router,
    recipes.router
]

for router in routers:
    api_router.include_router(router)