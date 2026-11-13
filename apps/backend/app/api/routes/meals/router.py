from fastapi import APIRouter

from app.api.routes.meals import meals, allocations, attendance, suggestions

router = APIRouter(tags = ["Meals"])

routers = [
    meals.router,
    allocations.router,
    attendance.router,
    suggestions.router,
]

for feature_router in routers:
    router.include_router(
        feature_router,
        prefix = "/households/{household_id}/meals"
    )
