from datetime import datetime, timezone
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import pytest
from asyncpg import Connection

from app.core.config import Settings
from app.integrations import qwen
from app.integrations.qwen import QwenClient
from app.models.auth import User
from app.services.households.access import HouseholdAccess

@pytest.fixture
def qwen_model_data() -> dict:

    return {
        "name": "qwen3.8-flash",
        "context_window": 1000000,
        "max_output": 131072,
        "default_output": 8192,
        "timeout": 180
    }

@pytest.fixture
def settings_data(qwen_model_data: dict) -> dict:

    return {
        "_secrets_dir": (),
        "POSTGRES_HOST": "localhost",
        "POSTGRES_PORT": 5432,
        "POSTGRES_DB": "test",
        "POSTGRES_USER": "test",
        "POSTGRES_PASSWORD": "test",
        "SESSION_LIFETIME_SECONDS": 3600,
        "FOODPLAN_WEB_ORIGINS": ["https://appassets.androidplatform.net"],
        "QWEN_API_KEY": "test-qwen-key",
        "QWEN_BASE_URL": "https://dashscope-intl.aliyuncs.com/compatible-mode/v1",
        "QWEN_THINKING": False,
        "QWEN_THINKING_BUDGET": 4096,
        "QWEN_MAX_REQUESTS": 2,
        "QWEN_MODELS": [
            qwen_model_data,
            {**qwen_model_data, "name": "qwen3.8-max-0902", "timeout": 600, "default_output": 32768}
        ],
        "QWEN_DEFAULT_MODEL": "qwen3.8-flash",
        "QWEN_THINKING_MODEL": "qwen3.8-max-0902"
    }

@pytest.fixture
def settings(settings_data: dict) -> Settings:

    return Settings(**settings_data)

@pytest.fixture
def qwen_client(monkeypatch, settings: Settings) -> QwenClient:

    provider = AsyncMock()
    provider.chat.completions.create.return_value = Mock(
        choices = [Mock(
            finish_reason = "stop",
            message = Mock(content = '{"changes": []}', refusal = None)
        )]
    )
    monkeypatch.setattr(qwen, "AsyncOpenAI", Mock(return_value = provider))

    return QwenClient(settings)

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
