import pytest

from app.integrations.qwen import QwenError
from app.schemas.households.households import HouseholdResponse
from tests.integration.fixtures.types import AuthenticatedUser

# Add @pytest.mark.anyio to all tests for async
pytestmark = pytest.mark.anyio

RECEIPT = "TESCO STORES 3274\nSEMI SKMD MLK 2PT\nCARRIER BAG\nBANANAS LOOSE 6"

def receipt_path(household: HouseholdResponse) -> str:

    return f"/households/{household.household_id}/updates/receipt"

# Create

async def test_scan_receipt_reads_food_only(
    client,
    db_connection,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    update_provider
):
    """
    Test
    1. The receipt's text is sent to AI Helper and the food read from it is returned
    2. Nothing is saved; the member checks the list before sending it as an update
    """

    update_provider.create_json_response.return_value = {"is_receipt": True, "items": [
        {"name": "Semi-skimmed milk", "quantity": 2.27, "unit": "l"},
        {"name": " Bananas ", "quantity": 6, "unit": "piece"}
    ]}
    food_before = await db_connection.fetchval("SELECT COUNT(*) FROM food_storage")

    response = await client.post(receipt_path(created_household), headers = authenticated_user.headers, json = {"text": RECEIPT})

    assert response.status_code == 200, response.text
    assert response.json() == {"items": [
        {"name": "Semi-skimmed milk", "quantity": "2.27", "unit": "l"},
        {"name": "Bananas", "quantity": "6", "unit": "piece"}
    ]}

    request = update_provider.create_json_response.await_args.kwargs

    assert request["user_prompt"] == '{"receipt_text":"TESCO STORES 3274\\nSEMI SKMD MLK 2PT\\nCARRIER BAG\\nBANANAS LOOSE 6"}'
    assert "Leave out everything that is not food or drink" in request["system_prompt"]
    assert await db_connection.fetchval("SELECT COUNT(*) FROM food_storage") == food_before

@pytest.mark.parametrize("result", [
    {"is_receipt": False, "items": []},
    {"is_receipt": True, "items": []}
])
async def test_scan_receipt_without_food(
    client,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    update_provider,
    result
):
    """
    Test
    1. Text that is not a receipt, or has no food on it, explains how to take a better photo
    """

    update_provider.create_json_response.return_value = result

    response = await client.post(receipt_path(created_household), headers = authenticated_user.headers, json = {"text": RECEIPT})

    assert response.status_code == 422
    assert response.json()["detail"].startswith("No food could be read from this receipt")

@pytest.mark.parametrize("data", [
    {"text": ""},
    {"text": "   "},
    {"text": "x" * 4001},
    {"text": "Milk", "image": "data:image/jpeg;base64,AAAA"}
])
async def test_scan_receipt_rejects_invalid_text(
    client,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    update_provider,
    data
):
    """
    Test
    1. Only text of a limited length is accepted; photos are read on the phone and never sent
    2. AI Helper is not asked
    """

    response = await client.post(receipt_path(created_household), headers = authenticated_user.headers, json = data)

    assert response.status_code == 422
    update_provider.create_json_response.assert_not_awaited()

@pytest.mark.parametrize(("provider_result", "status_code"), [
    (QwenError("private-provider-details"), 503),
    ({"is_receipt": True, "items": [{"name": "Milk", "quantity": 0, "unit": "l"}]}, 502),
    ({"is_receipt": True, "items": [{"name": "Milk", "quantity": 1, "unit": "l", "price": "1.20"}]}, 502),
    ({"is_receipt": True, "items": [{"name": f"Food {number}", "quantity": 1, "unit": "piece"} for number in range(21)]}, 502)
])
async def test_scan_receipt_provider_failures(
    client,
    authenticated_user: AuthenticatedUser,
    created_household: HouseholdResponse,
    update_provider,
    provider_result,
    status_code
):
    """
    Test
    1. A provider failure or invalid reading gives a clear message without provider details
    """

    if isinstance(provider_result, Exception):
        update_provider.create_json_response.side_effect = provider_result
    else:
        update_provider.create_json_response.return_value = provider_result

    response = await client.post(receipt_path(created_household), headers = authenticated_user.headers, json = {"text": RECEIPT})

    assert response.status_code == status_code
    assert "private-provider-details" not in response.text

async def test_scan_receipt_needs_household_membership(
    client,
    authenticated_user: AuthenticatedUser,
    another_household: HouseholdResponse,
    update_provider
):
    """
    Test
    1. People outside the household cannot send receipts to AI Helper for it
    """

    response = await client.post(receipt_path(another_household), headers = authenticated_user.headers, json = {"text": RECEIPT})

    assert response.status_code in (403, 404)
    update_provider.create_json_response.assert_not_awaited()
