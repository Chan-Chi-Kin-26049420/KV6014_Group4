import asyncpg

from app.core.config import Settings

def create_pool(settings: Settings) -> asyncpg.Pool:
    
    return asyncpg.create_pool(
        host = settings.postgres_host,
        port = settings.postgres_port,
        database = settings.postgres_db,
        user = settings.postgres_user,
        password = settings.postgres_password.get_secret_value(),
        min_size = 1,
        max_size = 5,
        timeout = 5,
        command_timeout = 5
    )
    