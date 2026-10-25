import asyncio
from unittest.mock import Mock

import pytest
from asyncpg import Connection
from fastapi_users import exceptions, schemas

from app.auth.database import UserDatabase
from app.auth.manager import UserManager

# Password validation for account creation and updates

@pytest.mark.parametrize(
    "length, accepted",
    [
        (7, False),
        (8, True),
        (128, True),
        (129, False)
    ]
)
def test_manager_password_length(length, accepted):
    """
    Test
    1. Manager accepts passwords at the minimum and maximum lengths
    2. Manager rejects passwords outside those boundaries
    """

    connection = Mock(spec = Connection)
    user_db = UserDatabase(connection)
    manager = UserManager(user_db)

    password = "a" * length

    user = schemas.BaseUserCreate(
        email = "noel@northumbria.ac.uk",
        password = password
    )

    if accepted:
        
        result = asyncio.run(
            manager.validate_password(password, user)
        )

        assert result is None

    else:
        
        with pytest.raises(exceptions.InvalidPasswordException):
            
            asyncio.run(
                manager.validate_password(password, user)
            )