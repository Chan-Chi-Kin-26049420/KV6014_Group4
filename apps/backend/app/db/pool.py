from psycopg_pool import AsyncConnectionPool

from app.core.config import Settings

def create_pool(settings: Settings) -> AsyncConnectionPool:
    
    return AsyncConnectionPool(
        kwargs = {
            "host": settings.postgres_host,
            "port": settings.postgres_port,
            "dbname": settings.postgres_db,
            "user": settings.postgres_user,
            "password": settings.postgres_password.get_secret_value(),
            "connect_timeout": 5,
        },
        min_size = 1,
        max_size = 5,
        timeout = 5,
        open = False
    )
    