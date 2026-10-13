from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.router import api_router
from app.core.config import Settings
from app.db.pool import create_pool

@asynccontextmanager
async def lifespan(app: FastAPI):
    
    settings = Settings()

    async with create_pool(settings) as pool:
        
        await pool.wait(timeout = 30)

        # Create initial settings
        app.state.settings = settings
        app.state.db_pool = pool

        yield

app = FastAPI(
    title = "FoodPlan API",
    version = "0.1.0",
    lifespan = lifespan
)

app.include_router(api_router)