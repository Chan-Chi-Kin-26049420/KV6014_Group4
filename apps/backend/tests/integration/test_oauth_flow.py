from unittest.mock import AsyncMock

import pytest
from fastapi_users import exceptions

from app.auth.database import UserDatabase
from app.auth.manager import UserManager
from app.repositories.auth import oauth_accounts
from app.schemas.auth import RegisterRequest

# Add @pytest.mark.anyio to all tests for async
pytestmark = pytest.mark.anyio

@pytest.fixture
def manager(db_connection):
    
    return UserManager(
        UserDatabase(db_connection)
    )

# Mock up return data from OAuth
@pytest.fixture
def oauth_data():
    
    return {
        "oauth_name": "google",
        "access_token": "sample-google-access-token",
        "account_id": "sample-google-account-id",
        "account_email": "noel@northumbria.ac.uk",
        "expires_at": 2000000000,
        "refresh_token": "sample-google-refresh-token"
    }

# OAuth registration

async def test_oauth_creates_user_and_account(
    manager,
    db_connection,
    oauth_data
):
    """
    Test
    1. First OAuth login creates a user and linked account
    2. Provider fields are stored correctly
    3. The returned user includes the linked account
    """

    user = await manager.oauth_callback(
        **oauth_data,
        is_verified_by_default = True
    )
    
    # Test users table

    record = await db_connection.fetchrow(
        "SELECT * FROM users WHERE user_id = $1",
        user.user_id
    )

    assert record is not None
    assert record["email"] == oauth_data["account_email"]
    assert record["password_hash"]
    assert record["is_verified"] is True
    
    # Test oauth_accounts table

    account = await db_connection.fetchrow(
        "SELECT * FROM oauth_accounts WHERE user_id = $1",
        user.user_id
    )

    assert account is not None

    for field, value in oauth_data.items():
        assert account[field] == value

    assert len(user.oauth_accounts) == 1
    assert user.oauth_accounts[0].oauth_account_id == account["oauth_account_id"]

async def test_oauth_login_updates_existing_account(
    manager,
    db_connection,
    oauth_data
):
    """
    Test
    1. Subsequent OAuth login updates provider tokens
    2. The same user and OAuth account are retained
    """

    first_user = await manager.oauth_callback(**oauth_data)
    first_account_id = first_user.oauth_accounts[0].oauth_account_id

    updated_data = oauth_data.copy()
    updated_data.update({
        "access_token": "new-google-access-token",
        "refresh_token": "new-google-refresh-token",
        "expires_at": 2000003600
    })

    updated_user = await manager.oauth_callback(**updated_data)

    assert updated_user.user_id == first_user.user_id

    account = await db_connection.fetchrow(
        "SELECT * FROM oauth_accounts WHERE user_id = $1",
        first_user.user_id
    )

    # Test revised data has been updated in database
    assert account["oauth_account_id"] == first_account_id
    assert account["access_token"] == updated_data["access_token"]
    assert account["refresh_token"] == updated_data["refresh_token"]
    assert account["expires_at"] == updated_data["expires_at"]

    assert updated_user.oauth_accounts[0].access_token == updated_data["access_token"]

    assert await db_connection.fetchval(
        "SELECT COUNT(*) FROM users"
    ) == 1

    assert await db_connection.fetchval(
        "SELECT COUNT(*) FROM oauth_accounts"
    ) == 1

# Existing account linking

async def test_oauth_links_existing_user_when_enabled(
    manager,
    db_connection,
    oauth_data
):
    """
    Test
    1. Email-based linking uses the existing user when enabled
    2. No second user is created
    """

    existing_user = await manager.create(
        RegisterRequest(
            email = oauth_data["account_email"],
            display_name = "Noel",
            password = "Test123!"
        ),
        safe = True
    )

    linked_user = await manager.oauth_callback(
        **oauth_data,
        associate_by_email = True
    )

    assert linked_user.user_id == existing_user.user_id
    assert len(linked_user.oauth_accounts) == 1

    account_user_id = await db_connection.fetchval(
        """
        SELECT user_id
        FROM oauth_accounts
        WHERE oauth_name = $1 AND account_id = $2
        """,
        oauth_data["oauth_name"],
        oauth_data["account_id"]
    )

    assert account_user_id == existing_user.user_id

    assert await db_connection.fetchval(
        "SELECT COUNT(*) FROM users"
    ) == 1

async def test_oauth_rejects_email_linking_when_disabled(
    manager,
    db_connection,
    oauth_data
):
    """
    Test
    1. Matching email does not automatically link when disabled
    2. The existing user remains without an OAuth account
    """

    await manager.create(
        RegisterRequest(
            email = oauth_data["account_email"],
            display_name = "Noel",
            password = "Test123!"
        ),
        safe = True
    )

    with pytest.raises(exceptions.UserAlreadyExists):
        
        await manager.oauth_callback(
            **oauth_data,
            associate_by_email = False
        )

    assert await db_connection.fetchval(
        "SELECT COUNT(*) FROM users"
    ) == 1

    assert await db_connection.fetchval(
        "SELECT COUNT(*) FROM oauth_accounts"
    ) == 0

# Transaction rollback

async def test_oauth_registration_rolls_back_when_linking_fails(
    manager,
    db_connection,
    oauth_data,
    monkeypatch
):
    """
    Test
    1. Failed OAuth account creation also rolls back the new user
    """

    failed_create = AsyncMock(
        side_effect = RuntimeError("Simulated failure for OAuth account creation")
    )

    # Replace create_oauth_account with failed_create
    monkeypatch.setattr(
        oauth_accounts,
        "create_oauth_account",
        failed_create
    )

    # Full transaction roll back
    with pytest.raises(
        RuntimeError,
        match = "Simulated failure for OAuth account creation"
    ):
        
        await manager.oauth_callback(**oauth_data)

    # Ensure create_oauth_account has been replaced and failed_create has been called
    failed_create.assert_awaited_once()

    assert await db_connection.fetchval("SELECT COUNT(*) FROM users") == 0
    assert await db_connection.fetchval("SELECT COUNT(*) FROM oauth_accounts") == 0
