from fastapi import APIRouter

from app.api.routes.food import history, items, needs, storage

router = APIRouter(tags = ["Food"])

routers = [
    items.router,
    storage.router,
    history.router,
    needs.router,
]

for feature_router in routers:
    router.include_router(
        feature_router,
        prefix = "/households/{household_id}/food"
    )
