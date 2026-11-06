import asyncio
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import pytest
from asyncpg import Connection
from fastapi import HTTPException

from app.repositories.households import households, memberships
from app.services.households.permissions import require_household_access
from app.services.households import households as household_service
from app.services.households.access import HouseholdAccess

# Read

@pytest.mark.parametrize(
    "household_exists, membership_status, membership_role, required_role, expected_status",
    [
        (False, None, None, "MEMBER", 404),
        (True, None, None, "MEMBER", 403),
        (True, "INACTIVE", "MEMBER", "MEMBER", 403),
        (True, "ACTIVE", "MEMBER", "MEMBER", None),
        (True, "ACTIVE", "OWNER", "MEMBER", None),
        (False, None, None, "OWNER", 404),
        (True, None, None, "OWNER", 403),
        (True, "INACTIVE", "OWNER", "OWNER", 403),
        (True, "ACTIVE", "MEMBER", "OWNER", 403),
        (True, "ACTIVE", "OWNER", "OWNER", None)
    ]
)
def test_resolve_household_access(
    monkeypatch,
    required_role,
    household_exists,
    membership_status,
    membership_role,
    expected_status
):
    """
    Test
    1. Missing households, missing memberships and inactive memberships are rejected
    2. Active members and owners can resolve member access and only owners resolve owner access
    3. Access carries the exact user, household and connection verified by the resolver
    """

    connection = Mock(spec = Connection)
    household_id = uuid4()
    user_id = uuid4()
    
    membership = (
        {"status": membership_status, "role": membership_role}
        if membership_status is not None else None
    )
    
    household_lookup = AsyncMock(return_value = {} if household_exists else None)
    membership_lookup = AsyncMock(return_value = membership)
    
    monkeypatch.setattr(households, "get_household_by_id", household_lookup)
    monkeypatch.setattr(memberships, "get_membership", membership_lookup)

    operation = require_household_access(
        connection,
        household_id = household_id,
        user_id = user_id,
        required_role = required_role
    )

    if expected_status is not None:

        with pytest.raises(HTTPException) as error:
            asyncio.run(operation)

        assert error.value.status_code == expected_status

        if expected_status == 404:
            expected_detail = "Household not found"
        elif required_role == "OWNER":
            expected_detail = "Only active household owners can update the household"
        else:
            expected_detail = "Active household membership required"

        assert error.value.detail == expected_detail

    else:

        access = asyncio.run(operation)

        assert access.connection is connection
        assert access.household_id == household_id
        assert access.user_id == user_id
        assert access.role == membership_role

    household_lookup.assert_awaited_once_with(connection, household_id)

    if household_exists:
        membership_lookup.assert_awaited_once_with(
            connection,
            household_id = household_id,
            user_id = user_id
        )
    else:
        membership_lookup.assert_not_awaited()

# Edge cases

def test_direct_household_update_rejects_member_access(
    monkeypatch,
    member_household_access: HouseholdAccess
):
    """
    Test
    1. A direct service caller cannot use member access for an owner-only update.
    2. Rejection happens before any database update.
    """

    update = AsyncMock()
    
    monkeypatch.setattr(households, "update_household_display_name", update)

    with pytest.raises(HTTPException) as error:
        asyncio.run(household_service.update_household_display_name(
            member_household_access,
            display_name = "Not allowed"
        ))

    assert error.value.status_code == 403
    
    update.assert_not_awaited()
