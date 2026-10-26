from contextlib import asynccontextmanager
from os import getenv

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import Settings
from app.db.pool import create_pool

@asynccontextmanager
async def lifespan(app: FastAPI):
    
    settings = Settings()

    async with create_pool(settings) as pool:

        # Create initial settings
        app.state.settings = settings
        app.state.db_pool = pool

        yield

app = FastAPI(
    title = "FoodPlan API",
    version = "0.1.0",
    lifespan = lifespan
)

# Explicit web origins support local development and the packaged Android WebView.
app.add_middleware(
    CORSMiddleware,
    allow_origins = getenv(
        "FOODPLAN_WEB_ORIGINS",
        "http://127.0.0.1:5173,http://localhost:5173,https://appassets.androidplatform.net"
    ).split(","),
    allow_methods = ["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers = ["Authorization", "Content-Type"]
)

app.include_router(api_router)