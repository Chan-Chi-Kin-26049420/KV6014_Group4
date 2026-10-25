import pytest
from pydantic import ValidationError

from app.schemas.meals.recipes import RecipeCreate

sample_recipe_data = {
    "name": "Chicken rice",
    "instructions": "Cook the chicken and serve with rice.",
    "servings": 2,
    "source_type": "USER"
}

# Create

@pytest.mark.parametrize("servings", [0, -1, 1.5])
def test_recipe_rejects_invalid_servings(servings):
    """
    Test
    1. Recipe servings must be a positive integer
    """

    data = sample_recipe_data.copy()
    data["servings"] = servings

    with pytest.raises(ValidationError) as error:
        RecipeCreate(**data)

    assert any(
        detail["loc"] == ("servings",)
        for detail in error.value.errors()
    )

@pytest.mark.parametrize(
    "field, value",
    [
        ("name", ""),
        ("name", "a" * 201),
        ("instructions", ""),
        ("source_type", "")
    ]
)
def test_recipe_rejects_invalid_text(
    field,
    value
):
    """
    Test
    1. Recipe text fields cannot be empty
    2. Recipe name cannot exceed 200 characters
    """

    data = sample_recipe_data.copy()
    data[field] = value

    with pytest.raises(ValidationError) as error:
        RecipeCreate(**data)

    assert any(
        detail["loc"] == (field,)
        for detail in error.value.errors()
    )

@pytest.mark.parametrize(
    "field",
    [
        "recipe_id",
        "household_id",
        "created_at",
        "updated_at"
    ]
)
def test_recipe_rejects_backend_controlled_fields(field):
    """
    Test
    1. Recipe creation rejects backend-controlled fields
    """

    data = sample_recipe_data.copy()
    data[field] = "unexpected"

    with pytest.raises(ValidationError) as error:
        RecipeCreate(**data)

    assert any(
        detail["loc"] == (field,) and detail["type"] == "extra_forbidden"
        for detail in error.value.errors()
    )