from fastapi import APIRouter

from app.api.routes.shopping import plans, purchases

router = APIRouter(tags = ["Shopping"])

routers = [
    plans.router,
    purchases.router,
]

for feature_router in routers:
    router.include_router(
        feature_router,
        prefix = "/households/{household_id}/shopping"
    )
