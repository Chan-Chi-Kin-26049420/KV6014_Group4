from typing import Annotated

from asyncpg import Connection
from fastapi import Depends
from fastapi import Request

from app.auth.database import UserDatabase
from app.auth.manager import UserManager
from app.auth.strategy import SessionStrategy
from app.core.config import Settings
from app.db.dependencies import get_connection

async def get_user_db(
    connection: Annotated[Connection, Depends(get_connection)]
) -> UserDatabase:

    return UserDatabase(connection)

async def get_user_manager(
    user_db: Annotated[UserDatabase, Depends(get_user_db)]
) -> UserManager:

    return UserManager(user_db)

async def get_session_strategy(
    request: Request,
    connection: Annotated[Connection, Depends(get_connection)]
) -> SessionStrategy:

    settings: Settings = request.app.state.settings

    return SessionStrategy(
        connection = connection,
        lifetime_seconds = settings.session_lifetime_seconds
    )