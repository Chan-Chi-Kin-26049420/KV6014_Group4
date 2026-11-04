from fastapi import APIRouter

from app.api.routes.updates import updates

router = APIRouter(tags = ["Updates"])

routers = [
    updates.router,
]

for feature_router in routers:
    router.include_router(
        feature_router,
        prefix = "/households/{household_id}/updates"
    )
