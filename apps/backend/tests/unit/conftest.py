from datetime import datetime, timezone
from unittest.mock import Mock
from uuid import uuid4

import pytest
from asyncpg import Connection

from app.models.auth import User
from app.services.households.access import HouseholdAccess

@pytest.fixture
def user() -> User:

    created_at = datetime(2026, 1, 1, tzinfo = timezone.utc)

    return User(
        user_id = uuid4(),
        email = "member@example.com",
        password_hash = "unused-in-unit-tests",
        is_active = True,
        is_superuser = False,
        is_verified = False,
        display_name = "Test member",
        created_at = created_at,
        updated_at = created_at
    )

@pytest.fixture
def member_household_access(user: User) -> HouseholdAccess:

    return HouseholdAccess(
        connection = Mock(spec = Connection),
        household_id = uuid4(),
        user_id = user.user_id,
        role = "MEMBER"
    )
