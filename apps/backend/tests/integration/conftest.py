import secrets
from collections.abc import AsyncIterator
from pathlib import Path
from uuid import UUID

import asyncpg
import pytest
from asyncpg import Connection
from fastapi import FastAPI
from httpx2 import ASGITransport, AsyncClient

from app.api.router import api_router
from app.core.config import Settings
from app.db.dependencies import get_connection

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

        # Execute SQL files in filename order
        for sql_path in sorted(sql_directory.glob("*.sql")):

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
        
# Fixture user accounts and households

@pytest.fixture
async def authenticated_user(client):

    data = {
        "email": "noel@northumbria.ac.uk",
        "display_name": "Noel",
        "password": "Test123!"
    }

    response = await client.post(
        "/auth/register",
        json = data
    )

    assert response.status_code == 201, response.text

    user = response.json()

    response = await client.post(
        "/auth/login",
        data = {
            "username": data["email"],
            "password": data["password"]
        }
    )

    assert response.status_code == 200, response.text

    return {
        "user_id": UUID(user["user_id"]),
        "token": response.json()["access_token"]
    }
    
@pytest.fixture
async def another_user(client):

    data = {
        "email": "another@northumbria.ac.uk",
        "display_name": "Another Member",
        "password": "Test123!"
    }

    response = await client.post("/auth/register", json = data)

    assert response.status_code == 201, response.text

    user = response.json()

    response = await client.post(
        "/auth/login",
        data = {
            "username": data["email"],
            "password": data["password"]
        }
    )

    assert response.status_code == 200, response.text

    return {
        "user_id": UUID(user["user_id"]),
        "token": response.json()["access_token"]
    }
    
@pytest.fixture
async def created_household(client, authenticated_user):

    response = await client.post(
        "/households",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" },
        json = {"display_name": "Noel's Household"}
    )

    assert response.status_code == 201, response.text

    return response.json()

@pytest.fixture
async def another_household(client, another_user):

    response = await client.post(
        "/households",
        headers = { "Authorization": f"Bearer {another_user['token']}" },
        json = { "display_name": "Another Household" }
    )

    assert response.status_code == 201, response.text

    return response.json()
