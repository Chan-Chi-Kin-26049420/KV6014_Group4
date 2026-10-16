from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID

@dataclass
class OAuthAccount:
    """ External OAuth account """

    oauth_account_id: UUID
    user_id: UUID

    oauth_name: str
    account_id: str
    account_email: str

    access_token: str = field(repr=False)
    expires_at: int | None
    refresh_token: str | None = field(repr=False)

    @property
    def id(self) -> UUID:
        return self.oauth_account_id

@dataclass
class User:
    """ Internal account """

    user_id: UUID
    email: str
    password_hash: str = field(repr = False)
    is_active: bool
    is_superuser: bool
    is_verified: bool

    display_name: str
    created_at: datetime
    updated_at: datetime

    oauth_accounts: list[OAuthAccount] = field(default_factory = list)

    @property
    def id(self) -> UUID:
        return self.user_id

    @property
    def hashed_password(self) -> str:
        return self.password_hash
