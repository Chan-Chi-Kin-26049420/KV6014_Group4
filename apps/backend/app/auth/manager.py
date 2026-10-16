from uuid import UUID

from fastapi import Request
from fastapi_users import BaseUserManager, UUIDIDMixin, exceptions, schemas

from app.auth.database import UserDatabase
from app.models.auth import User

class UserManager(UUIDIDMixin, BaseUserManager[User, UUID]):

    def __init__(self, user_db: UserDatabase):
        
        super().__init__(user_db)
        self.connection = user_db.connection

    async def validate_password(
        self,
        password: str,
        user: schemas.BaseUserCreate | User
    ) -> None:

        if not 8 <= len(password) <= 128:
            raise exceptions.InvalidPasswordException(
                reason = "Password must contain between 8 and 128 characters"
            )

    async def oauth_callback(
        self,
        oauth_name: str,
        access_token: str,
        account_id: str,
        account_email: str,
        expires_at: int | None = None,
        refresh_token: str | None = None,
        request: Request | None = None,
        *,
        associate_by_email: bool = True,
        is_verified_by_default: bool = True
    ) -> User:

        async with self.connection.transaction():
            
            return await super().oauth_callback(
                oauth_name = oauth_name,
                access_token = access_token,
                account_id = account_id,
                account_email = account_email,
                expires_at = expires_at,
                refresh_token = refresh_token,
                request = request,
                associate_by_email = associate_by_email,
                is_verified_by_default = is_verified_by_default
            )