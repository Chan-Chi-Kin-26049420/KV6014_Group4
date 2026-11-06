from fastapi import APIRouter

from app.api.routes.food import conversions, history, items, needs, storage

router = APIRouter(tags = ["Food"])

routers = [
    items.router,
    storage.router,
    history.router,
    needs.router,
    conversions.router,
]

for feature_router in routers:
    router.include_router(
        feature_router,
        prefix = "/households/{household_id}/food"
    )
