from typing import Any
from uuid import UUID

from asyncpg import Connection, Record, UniqueViolationError
from fastapi_users import exceptions
from fastapi_users.db import BaseUserDatabase

from app.models.auth import OAuthAccount, User
from app.repositories.auth import oauth_accounts, users

class UserDatabase(BaseUserDatabase[User, UUID]):

    def __init__(self, connection: Connection):
        
        self.connection = connection

    async def _to_user(self, record: Record) -> User:

        account_records = await oauth_accounts.get_oauth_accounts_by_user_id(
            self.connection,
            record["user_id"]
        )

        return User(
            **dict(record),
            oauth_accounts = [
                OAuthAccount(**dict(account)) 
                for account in account_records
            ]
        )
        
    async def create(self, create_dict: dict[str, Any]) -> User:
        
        data = create_dict.copy()

        data["email"] = data["email"].lower()
        data["password_hash"] = data.pop("hashed_password")
        data.setdefault("display_name", "FoodPlan Beginner")

        try:
            
            record = await users.create_user(
                self.connection,
                **data
            )

        except UniqueViolationError as error:
            
            if error.constraint_name == "users_email_key":
                raise exceptions.UserAlreadyExists() from error

            raise

        return await self._to_user(record)
    
    async def add_oauth_account(
        self,
        user: User,
        create_dict: dict[str, Any]
    ) -> User:

        await oauth_accounts.create_oauth_account(
            self.connection,
            user_id = user.user_id,
            **create_dict
        )

        updated_user = await self.get_by_user_id(user.user_id)

        # Raise exception when user account is not yet created
        if updated_user is None:
            raise exceptions.UserNotExists()

        return updated_user
    
    async def get(self, id: UUID) -> User | None:
        return await self.get_by_user_id(id)

    async def get_by_user_id(self, user_id: UUID) -> User | None:
        
        record = await users.get_user_by_id(
            self.connection, 
            user_id
        )

        if record is None:
            return None

        return await self._to_user(record)

    async def get_by_email(self, email: str) -> User | None:
        
        record = await users.get_user_by_email(
            self.connection,
            email.lower()
        )

        if record is None:
            return None

        return await self._to_user(record)

    async def get_by_oauth_account(
        self,
        oauth: str,
        account_id: str
    ) -> User | None:

        account = await oauth_accounts.get_oauth_account_by_identity(
            self.connection,
            oauth_name = oauth,
            account_id = account_id
        )

        if account is None:
            return None

        return await self.get_by_user_id(account["user_id"])

    async def update(
        self,
        user: User,
        update_dict: dict[str, Any]
    ) -> User:

        data = update_dict.copy()

        if not data:
            return user

        if "email" in data:
            data["email"] = data["email"].lower()

        if "hashed_password" in data:
            data["password_hash"] = data.pop("hashed_password")

        try:
            
            record = await users.update_user(
                self.connection,
                user_id = user.user_id,
                updates = data
            )

        except UniqueViolationError as error:
            
            # Prohibit updating email to an existing email
            if error.constraint_name == "users_email_key":
                raise exceptions.UserAlreadyExists() from error

            raise

        if record is None:
            raise exceptions.UserNotExists()

        return await self._to_user(record)
    
    async def update_oauth_account(
        self,
        user: User,
        oauth_account: OAuthAccount,
        update_dict: dict[str, Any]
    ) -> User:

        if not update_dict:
            return user

        record = await oauth_accounts.update_oauth_account(
            self.connection,
            oauth_account_id = oauth_account.oauth_account_id,
            user_id = user.user_id,
            updates = update_dict
        )

        if record is None:
            raise LookupError("OAuth account not found")

        # Check user account after update
        updated_user = await self.get_by_user_id(user.user_id)

        if updated_user is None:
            raise exceptions.UserNotExists()

        return updated_user