from fastapi import APIRouter, Depends

from app.api.dependencies import get_household_member
from app.api.routes import auth, health, households, invitations, notifications, users
from app.api.routes.food.router import router as food_router
from app.api.routes.meals import recipes, suggestions
from app.api.routes.meals.router import router as meal_router
from app.api.routes.shopping.router import router as shopping_router
from app.api.routes.updates.router import router as update_router
from app.auth.backend import current_active_user

api_router = APIRouter()

protected_router = APIRouter(
    dependencies = [Depends(current_active_user)]
)

household_function_router = APIRouter(
    dependencies = [Depends(get_household_member)]
)

routers_with_household_functions = [food_router, meal_router, recipes.router, suggestions.router, shopping_router, update_router]

for router in routers_with_household_functions:
    household_function_router.include_router(router)

# Add all to protected router except for health and auth (to be public)
protected_router.include_router(users.router)
protected_router.include_router(notifications.router)
protected_router.include_router(invitations.router)
protected_router.include_router(households.router)
protected_router.include_router(household_function_router)

api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(protected_router)
