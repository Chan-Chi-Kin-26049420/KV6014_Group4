from decimal import Decimal
from uuid import UUID

import pytest

# Add @pytest.mark.anyio to all tests for async
pytestmark = pytest.mark.anyio

# Read

@pytest.mark.parametrize(
    "current_quantity, allocated_quantity, storage_status, included",
    [
        ("500.25", "0.00", "AVAILABLE", True),
        ("500.25", "200.00", "AVAILABLE", True),
        ("500.25", "500.25", "AVAILABLE", False),
        ("100.00", "200.00", "AVAILABLE", False),
        ("0.00", "0.00", "AVAILABLE", False),
        ("0.00", "0.00", "CONSUMED", False),
        ("0.00", "0.00", "DISCARDED", False)
    ]
)
async def test_get_unplanned_food_storage(
    client,
    db_connection,
    authenticated_user,
    created_household,
    created_meal,
    created_food_storage,
    current_quantity,
    allocated_quantity,
    storage_status,
    included
):
    """
    Test
    1. Available storage with positive unallocated quantity is listed
    2. Fully allocated, overallocated and zero stock are excluded
    3. Consumed and discarded storage are excluded
    4. Listed storage includes quantity and food state information
    """

    household_id = created_household["household_id"]
    storage_id = UUID(created_food_storage["storage_id"])

    if Decimal(allocated_quantity) > 0:

        response = await client.post(
            f"/households/{household_id}"
            f"/meals/{created_meal['meal_id']}/allocations",
            headers = { "Authorization": f"Bearer {authenticated_user['token']}" },
            json = {
                "storage_id": str(storage_id),
                "allocated_quantity": allocated_quantity
            }
        )

        assert response.status_code == 201

    await db_connection.execute(
        """
        UPDATE food_storage
        SET current_quantity = $1::numeric, status = $2, is_leftover = TRUE
        WHERE storage_id = $3
        """,
        Decimal(current_quantity),
        storage_status,
        storage_id
    )

    response = await client.get(
        f"/households/{household_id}/food/storage/unplanned",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" }
    )

    assert response.status_code == 200

    body = response.json()

    if included:

        assert len(body) == 1

        item = body[0]

        assert item["storage_id"] == str(storage_id)
        assert item["household_id"] == household_id
        assert Decimal(item["current_quantity"]) == Decimal(current_quantity)
        assert Decimal(item["allocated_quantity"]) == Decimal(allocated_quantity)
        assert Decimal(item["remaining_quantity"]) == (
            Decimal(current_quantity) - Decimal(allocated_quantity)
        )
        assert item["unit"] == "g"
        assert item["is_opened"] is True
        assert item["is_leftover"] is True
        assert item["food_state"] == "RAW"

    else:

        assert body == []
        
async def test_unplanned_food_storage_excludes_other_households(
    client,
    another_user,
    another_household,
    created_food_storage
):
    """
    Test
    1. Another household's unallocated storage is excluded
    2. A household without storage receives an empty list
    """

    response = await client.get(
        f"/households/{another_household['household_id']}"
        f"/food/storage/unplanned",
        headers = { "Authorization": f"Bearer {another_user['token']}" }
    )

    assert response.status_code == 200
    assert response.json() == []
