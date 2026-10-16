from datetime import datetime, timedelta, timezone
from uuid import UUID

from asyncpg import Connection
from fastapi_users import exceptions
from fastapi_users.authentication.strategy import Strategy
from fastapi_users.manager import BaseUserManager

from app.core.security import generate_session_token, hash_session_token
from app.models.auth import User
from app.repositories.auth import sessions

class SessionStrategy(Strategy[User, UUID]):

    def __init__(
        self,
        connection: Connection,
        lifetime_seconds: int
    ):
        
        if lifetime_seconds <= 0:
            raise ValueError("Session lifetime must be greater than zero")

        self.connection = connection
        self.lifetime_seconds = lifetime_seconds

    async def write_token(self, user: User) -> str:

        token = generate_session_token()
        token_hash = hash_session_token(token)

        expires_at = datetime.now(timezone.utc) + timedelta(
            seconds = self.lifetime_seconds
        )

        await sessions.create_session(
            self.connection,
            user_id = user.user_id,
            token_hash = token_hash,
            expires_at = expires_at
        )

        return token

    async def read_token(
        self,
        token: str | None,
        user_manager: BaseUserManager[User, UUID]
    ) -> User | None:

        if not token:
            return None

        token_hash = hash_session_token(token)

        session = await sessions.get_active_session(
            self.connection,
            token_hash
        )

        if session is None:
            return None

        try:
            
            return await user_manager.get(session["user_id"])

        except exceptions.UserNotExists:
            
            return None

    async def destroy_token(
        self,
        token: str,
        user: User
    ) -> None:

        token_hash = hash_session_token(token)

        session = await sessions.get_active_session(
            self.connection,
            token_hash
        )

        if session is None:
            return

        if session["user_id"] != user.user_id:
            return

        # Mark as revoked in the database instead of deleting the record
        await sessions.revoke_session(
            self.connection,
            session["session_id"]
        )