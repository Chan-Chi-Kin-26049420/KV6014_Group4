import secrets
from collections.abc import AsyncIterator
from pathlib import Path

import asyncpg
import pytest
from asyncpg import Connection
from fastapi import FastAPI
from httpx2 import ASGITransport, AsyncClient

from app.api.router import api_router
from app.core.config import Settings
from app.db.dependencies import get_connection
from tests.integration.fixtures.users import authenticated_user, another_user
from tests.integration.fixtures.updates import proposed_changes, update_provider, interpreted_update, whole_food_storage
from tests.integration.fixtures.households import (
    created_household,
    another_household,
    household_access,
    concurrent_household_access,
)
from tests.integration.fixtures.food import (
    created_food_item,
    storage_data,
    created_food_storage,
    another_household_food_item,
)
from tests.integration.fixtures.meals import (
    created_recipe,
    another_household_recipe,
    created_meal,
    another_household_meal,
    created_food_allocation,
    created_meal_attendance,
)

# Common fixtures

@pytest.fixture
def anyio_backend():

    return "asyncio"

@pytest.fixture
def settings() -> Settings:
    
    return Settings()

@pytest.fixture
async def db_connection(
    anyio_backend,
    settings: Settings
) -> AsyncIterator[Connection]:
    """ Create an isolated schema in real postgres """

    sql_directory = Path(__file__).resolve().parents[2] / "sql"

    connection = await asyncpg.connect(
        host = settings.postgres_host,
        port = settings.postgres_port,
        database = settings.postgres_db,
        user = settings.postgres_user,
        password = settings.postgres_password.get_secret_value()
    )

    schema_name = "test_" + secrets.token_hex(8)

    try:
        
        await connection.execute(
            f'CREATE SCHEMA "{schema_name}"'
        )

        await connection.execute(
            f'SET search_path TO "{schema_name}"'
        )

        # Execute SQL files in filename order; demo data is for development databases only
        for sql_path in sorted(sql_directory.glob("*.sql")):

            if "demo" in sql_path.name:
                continue

            sql = sql_path.read_text(encoding = "utf-8")

            await connection.execute(sql)

        yield connection

    finally:
        
        try:
            
            # Roll back unfinished transactions before cleanup
            if connection.is_in_transaction():
                await connection.execute("ROLLBACK")

            await connection.execute(
                "SET search_path TO public"
            )

            await connection.execute(
                f'DROP SCHEMA IF EXISTS "{schema_name}" CASCADE'
            )

        finally:
            
            await connection.close()

@pytest.fixture
async def another_db_connection(db_connection, settings):

    schema_name = await db_connection.fetchval(
        "SELECT current_schema()"
    )

    connection = await asyncpg.connect(
        host = settings.postgres_host,
        port = settings.postgres_port,
        database = settings.postgres_db,
        user = settings.postgres_user,
        password = settings.postgres_password.get_secret_value()
    )

    try:

        await connection.execute(
            "SELECT set_config('search_path', $1, false)",
            schema_name
        )

        yield connection

    finally:

        await connection.close()

@pytest.fixture
def app(
    db_connection: Connection,
    settings: Settings
) -> FastAPI:
    """ Create a test application """

    test_app = FastAPI()
    test_app.state.settings = settings
    test_app.include_router(api_router)

    async def override_get_connection() -> AsyncIterator[Connection]:
        
        yield db_connection

    test_app.dependency_overrides[get_connection] = override_get_connection

    return test_app

@pytest.fixture
async def client(app: FastAPI) -> AsyncIterator[AsyncClient]:
    """ Create a HTTP client for mocking android client """

    async with AsyncClient(
        transport = ASGITransport(app = app),
        base_url = "http://test"
    ) as test_client:
        
        yield test_client
