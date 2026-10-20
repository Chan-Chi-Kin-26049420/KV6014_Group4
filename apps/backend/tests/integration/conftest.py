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
        
# Fixture: user accounts and households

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

# Fixture: food item and storage

@pytest.fixture
async def created_food_item(client, authenticated_user, created_household):

    data = {
        "name": "Household rice",
        "category": "Grains",
        "default_unit": "g"
    }

    response = await client.post(
        f"/households/{created_household['household_id']}/food/items",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" },
        json = data
    )

    assert response.status_code == 201, response.text

    return response.json()

@pytest.fixture
def storage_data(created_food_item):

    return {
        "fooditem_id": created_food_item["fooditem_id"],
        "current_quantity": "500.25",
        "unit": "g",
        "is_opened": True,
        "food_state": "RAW",
        "is_leftover": False,
        "storage_location": "Fridge"
    }

@pytest.fixture
async def created_food_storage(
    client,
    authenticated_user,
    created_household,
    storage_data
):

    response = await client.post(
        f"/households/{created_household['household_id']}/food/storage",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" },
        json = storage_data
    )

    assert response.status_code == 201, response.text

    return response.json()

@pytest.fixture
async def another_household_food_item(
    client,
    another_user,
    another_household
):

    household_id = another_household["household_id"]

    data = {
        "name": "Other household rice",
        "category": "Grains",
        "default_unit": "g"
    }

    response = await client.post(
        f"/households/{household_id}/food/items",
        headers = { "Authorization": f"Bearer {another_user['token']}" },
        json = data
    )

    assert response.status_code == 201, response.text

    return response.json()

# Fixture: recipe, meal and allocation

@pytest.fixture
async def created_recipe(client, authenticated_user, created_household):

    response = await client.post(
        f"/households/{created_household['household_id']}/recipes",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" },
        json = {
            "name": "Chicken rice",
            "instructions": "Cook the chicken and serve with rice.",
            "servings": 2,
            "source_type": "USER"
        }
    )

    assert response.status_code == 201

    return response.json()

@pytest.fixture
async def another_household_recipe(client, another_user, another_household):

    response = await client.post(
        f"/households/{another_household['household_id']}/recipes",
        headers = { "Authorization": f"Bearer {another_user['token']}" },
        json = {
            "name": "Vegetable rice",
            "instructions": "Cook the vegetables and serve with rice.",
            "servings": 2,
            "source_type": "USER"
        }
    )

    assert response.status_code == 201

    return response.json()

@pytest.fixture
async def created_meal(client, authenticated_user, created_household):

    response = await client.post(
        f"/households/{created_household['household_id']}/meals",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" },
        json = {
            "meal_date": "2026-10-21",
            "meal_type": "DINNER",
            "description": "Chicken rice"
        }
    )

    assert response.status_code == 201

    return response.json()

@pytest.fixture
async def another_household_meal(client, another_user, another_household):

    response = await client.post(
        f"/households/{another_household['household_id']}/meals",
        headers = { "Authorization": f"Bearer {another_user['token']}" },
        json = {
            "meal_date": "2026-10-21",
            "meal_type": "DINNER",
            "description": "Vegetable rice"
        }
    )

    assert response.status_code == 201

    return response.json()

@pytest.fixture
async def created_food_allocation(
    client,
    authenticated_user,
    created_household,
    created_meal,
    created_food_storage
):

    response = await client.post(
        f"/households/{created_household['household_id']}"
        f"/meals/{created_meal['meal_id']}/allocations",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" },
        json = {
            "storage_id": created_food_storage["storage_id"],
            "allocated_quantity": "200.00"
        }
    )

    assert response.status_code == 201

    return response.json()

@pytest.fixture
async def created_meal_attendance(
    client,
    authenticated_user,
    created_household,
    created_meal
):

    response = await client.put(
        f"/households/{created_household['household_id']}"
        f"/meals/{created_meal['meal_id']}/attendance/me",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" },
        json = { "attendance_status": "ATTENDING" }
    )

    assert response.status_code == 200

    return response.json()
