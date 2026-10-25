from uuid import UUID

import pytest

from app.repositories.food import history as food_history
from app.schemas.households.households import HouseholdResponse
from tests.integration.fixtures.types import AuthenticatedUser

# Add @pytest.mark.anyio to all tests for async
pytestmark = pytest.mark.anyio

# Update

@pytest.mark.parametrize("action", ["consume", "discard"])
async def test_reduce_food_storage_rolls_back_when_history_fails(
    client,
    db_connection,
    monkeypatch,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    created_food_storage,
    action
):
    """
    Test
    1. Failure writing status history rolls back the stock change
    2. Quantity history already inserted in the transaction is also rolled back
    """

    household_id = str(created_household.household_id)
    storage_id = UUID(created_food_storage["storage_id"])

    storage_before = await db_connection.fetchrow(
        "SELECT * FROM food_storage WHERE storage_id = $1",
        storage_id
    )

    history_before = await db_connection.fetch(
        "SELECT * FROM food_history WHERE storage_id = $1 ORDER BY history_id",
        storage_id
    )

    original_create_history = food_history.create_food_history

    async def fail_status_history(connection, **values):

        if values["change_type"] == "STATUS":
            raise RuntimeError("History write failed")

        return await original_create_history(connection, **values)

    monkeypatch.setattr(
        food_history,
        "create_food_history",
        fail_status_history
    )

    with pytest.raises(RuntimeError, match = "History write failed"):

        await client.post(
            f"/households/{household_id}/food/storage/{storage_id}/{action}",
            headers = authenticated_user.headers,
            json = { "quantity": "500.25" }
        )

    storage_after = await db_connection.fetchrow(
        "SELECT * FROM food_storage WHERE storage_id = $1",
        storage_id
    )

    history_after = await db_connection.fetch(
        "SELECT * FROM food_history WHERE storage_id = $1 ORDER BY history_id",
        storage_id
    )

    assert storage_after == storage_before
    assert history_after == history_before

# Create and Update

@pytest.mark.parametrize("operation", ["create", "update"])
async def test_food_storage_write_rolls_back_when_history_fails(
    client,
    db_connection,
    monkeypatch,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    created_food_storage,
    operation
):
    """
    Test
    1. Creating or updating storage is rolled back if history cannot be saved
    2. Existing storage and history remain unchanged
    """

    household_id = created_household.household_id
    storage_id = created_food_storage["storage_id"]

    storage_before = await db_connection.fetch(
        """
        SELECT *
        FROM food_storage
        WHERE household_id = $1
        ORDER BY storage_id
        """,
        household_id
    )

    history_before = await db_connection.fetch(
        """
        SELECT *
        FROM food_history
        WHERE household_id = $1
        ORDER BY history_id
        """,
        household_id
    )

    async def fail_history(connection, **values):
        raise RuntimeError("History write failed")

    monkeypatch.setattr(
        food_history,
        "create_food_history",
        fail_history
    )

    headers = authenticated_user.headers

    with pytest.raises(RuntimeError, match = "History write failed"):

        if operation == "create":

            await client.post(
                f"/households/{household_id}/food/storage",
                headers = headers,
                json = {
                    "fooditem_id": created_food_storage["fooditem_id"],
                    "current_quantity": "100.25",
                    "unit": "g"
                }
            )

        else:

            await client.patch(
                f"/households/{household_id}/food/storage/{storage_id}",
                headers = headers,
                json = { "current_quantity": "300.25" }
            )

    storage_after = await db_connection.fetch(
        """
        SELECT *
        FROM food_storage
        WHERE household_id = $1
        ORDER BY storage_id
        """,
        household_id
    )

    history_after = await db_connection.fetch(
        """
        SELECT *
        FROM food_history
        WHERE household_id = $1
        ORDER BY history_id
        """,
        household_id
    )

    assert storage_after == storage_before
    assert history_after == history_before
