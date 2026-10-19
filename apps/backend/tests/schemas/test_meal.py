from datetime import date
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.schemas.meal import MealCreate

sample_meal_data = {
    "meal_date": "2026-10-20",
    "meal_type": "DINNER",
    "description": "Chicken rice"
}

@pytest.mark.parametrize(
    "meal_type",
    ["BREAKFAST", "LUNCH", "DINNER", "SNACK"]
)
def test_meal_accepts_supported_meal_type(meal_type):
    """
    Test
    1. Supported meal types are accepted
    2. Meal date is parsed from the request string
    """

    data = sample_meal_data.copy()
    data["meal_type"] = meal_type

    request = MealCreate(**data)

    assert request.meal_type == meal_type
    assert request.meal_date == date(2026, 10, 20)

@pytest.mark.parametrize("meal_type", ["SUPPER", "dinner", ""])
def test_meal_rejects_invalid_meal_type(meal_type):
    """
    Test
    1. Unsupported, lowercase and empty meal types are rejected
    """

    data = sample_meal_data.copy()
    data["meal_type"] = meal_type

    with pytest.raises(ValidationError) as error:
        MealCreate(**data)

    assert any(
        detail["loc"] == ("meal_type",)
        for detail in error.value.errors()
    )

@pytest.mark.parametrize("description", ["", "a" * 201])
def test_meal_rejects_invalid_description(description):
    """
    Test
    1. Meal description cannot be empty
    2. Meal description cannot exceed 200 characters
    """

    data = sample_meal_data.copy()
    data["description"] = description

    with pytest.raises(ValidationError) as error:
        MealCreate(**data)

    assert any(
        detail["loc"] == ("description",)
        for detail in error.value.errors()
    )

def test_meal_can_be_created_without_recipe():
    """
    Test
    1. Meal creation does not require a recipe or remarks
    2. Omitted recipe and remarks default to None
    """

    request = MealCreate(**sample_meal_data)

    assert request.recipe_id is None
    assert request.remarks is None

def test_meal_accepts_recipe_and_remarks():
    """
    Test
    1. An optional recipe ID is parsed as a UUID
    2. Optional remarks are retained
    """

    recipe_id = uuid4()

    data = sample_meal_data.copy()
    data["recipe_id"] = str(recipe_id)
    data["remarks"] = "Prepare at 7 pm"

    request = MealCreate(**data)

    assert request.recipe_id == recipe_id
    assert request.remarks == "Prepare at 7 pm"

@pytest.mark.parametrize(
    "field",
    [
        "meal_id",
        "household_id",
        "status",
        "created_at",
        "updated_at"
    ]
)
def test_meal_rejects_backend_controlled_fields(field):
    """
    Test
    1. Meal creation rejects backend-controlled fields
    """

    data = sample_meal_data.copy()
    data[field] = "unexpected"

    with pytest.raises(ValidationError) as error:
        MealCreate(**data)

    assert any(
        detail["loc"] == (field,) and detail["type"] == "extra_forbidden"
        for detail in error.value.errors()
    )
