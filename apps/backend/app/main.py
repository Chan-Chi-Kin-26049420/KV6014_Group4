from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import Settings
from app.core.logging import configure_logging
from app.db.pool import create_pool
from app.integrations.qwen import QwenClient

settings = Settings()
configure_logging()

@asynccontextmanager
async def lifespan(app: FastAPI):

    async with create_pool(settings) as pool:

        # Create initial settings
        app.state.settings = settings
        app.state.db_pool = pool
        app.state.qwen_client = QwenClient(settings)

        try:

            yield

        finally:

            await app.state.qwen_client.close()

app = FastAPI(
    title = "FoodPlan API",
    version = "0.1.0",
    lifespan = lifespan
)

# Explicit web origins that support local development and packaged Android WebView
app.add_middleware(
    CORSMiddleware,
    allow_origins = settings.web_origins,
    allow_methods = ["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers = ["Authorization", "Content-Type"]
)

app.include_router(api_router)
