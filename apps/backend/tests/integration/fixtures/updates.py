from unittest.mock import AsyncMock, Mock

import pytest

from app.integrations.qwen import QwenClient
from app.integrations.dependencies import get_qwen_client
from tests.dates import day

@pytest.fixture
def proposed_changes(created_food_storage, created_meal):

    return [
        {
            "action": "add_food",
            "item": {"name": "Demo carrots", "category": "Vegetables", "default_unit": "piece"},
            "storage": {"current_quantity": "2", "unit": "piece"}
        },
        {"action": "consume_food", "storage_id": created_food_storage["storage_id"], "quantity": "100"},
        {
            "action": "add_meal",
            "meal": {"meal_date": day(2), "meal_type": "DINNER", "description": "Rice and carrots"}
        },
        {"action": "set_attendance", "meal_id": created_meal["meal_id"], "attendance_status": "NOT_ATTENDING"}
    ]

@pytest.fixture
def update_provider(app, settings, proposed_changes):

    provider = Mock(spec = QwenClient)
    provider.settings = settings
    provider.models = {model.name: model for model in settings.qwen_models}
    provider.get_model.side_effect = lambda: QwenClient.get_model(provider)
    provider.create_json_response = AsyncMock(return_value = {"changes": proposed_changes, "questions": []})
    app.dependency_overrides[get_qwen_client] = lambda: provider

    return provider

@pytest.fixture
async def interpreted_update(client, authenticated_user, created_household, update_provider):

    response = await client.post(
        f"/households/{created_household.household_id}/updates/interpret",
        headers = authenticated_user.headers,
        json = {"text": "Bought two carrots, used 100 g rice, plan dinner and I will be out tomorrow.", "local_date": day()}
    )

    assert response.status_code == 200, response.text

    return response.json()

@pytest.fixture
async def whole_food_storage(client, authenticated_user, created_household, created_food_storage):

    response = await client.patch(
        f"/households/{created_household.household_id}/food/storage/{created_food_storage['storage_id']}",
        headers = authenticated_user.headers,
        json = {"current_quantity": "500"}
    )

    assert response.status_code == 200, response.text

    return response.json()
