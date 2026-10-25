from decimal import Decimal

import pytest

# Add @pytest.mark.anyio to all tests for async
pytestmark = pytest.mark.anyio

# Read

@pytest.mark.parametrize(
    "allocated_quantity, remaining_quantity",
    [
        ("0.00", "500.25"),
        ("200.00", "300.25"),
        ("500.25", "0.00")
    ]
)
async def test_get_food_storage_availability(
    client,
    authenticated_user,
    created_household,
    created_meal,
    created_food_storage,
    allocated_quantity,
    remaining_quantity
):
    """
    Test
    1. Availability reflects no allocation, partial allocation and full allocation
    2. Actual stock quantity remains unchanged
    """

    household_id = created_household["household_id"]
    storage_id = created_food_storage["storage_id"]

    if Decimal(allocated_quantity) > 0:

        response = await client.post(
            f"/households/{household_id}"
            f"/meals/{created_meal['meal_id']}/allocations",
            headers = { "Authorization": f"Bearer {authenticated_user['token']}" },
            json = {
                "storage_id": storage_id,
                "allocated_quantity": allocated_quantity
            }
        )

        assert response.status_code == 201

    response = await client.get(
        f"/households/{household_id}/food/storage/{storage_id}/availability",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" }
    )

    assert response.status_code == 200

    body = response.json()

    assert body["storage_id"] == storage_id
    assert body["household_id"] == household_id
    assert body["unit"] == "g"
    assert Decimal(body["current_quantity"]) == Decimal("500.25")
    assert Decimal(body["allocated_quantity"]) == Decimal(allocated_quantity)
    assert Decimal(body["remaining_quantity"]) == Decimal(remaining_quantity)
