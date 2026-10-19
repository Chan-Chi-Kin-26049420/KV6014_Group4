from decimal import Decimal
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.schemas.food import FoodItemCreate, FoodStorageCreate, FoodAllocationCreate

sample_food_item_data = {
    "name": "Chicken",
    "category": "Meat",
    "default_unit": "g"
}

sample_food_storage_data = {
    "fooditem_id": uuid4(),
    "current_quantity": "500",
    "unit": "g"
}

sample_food_allocation_data = {
    "storage_id": uuid4(),
    "allocated_quantity": "200"
}

# Food item

def test_food_item_create():
    """
    Test
    1. Valid food item data passes schema validation
    2. Leading and trailing whitespace is removed
    3. Spaces within the food name are preserved
    """

    request = FoodItemCreate(
        name = "  Chicken Breast  ",
        category = "  Meat  ",
        default_unit = "  g  "
    )

    assert request.name == "Chicken Breast"
    assert request.category == "Meat"
    assert request.default_unit == "g"

@pytest.mark.parametrize(
    "length, accepted",
    [
        (0, False),
        (1, True),
        (100, True),
        (101, False)
    ]
)
def test_food_item_name_length(length, accepted):
    """
    Test
    1. Food name length boundaries are enforced
    """

    data = sample_food_item_data.copy()
    data["name"] = "a" * length

    if accepted:

        request = FoodItemCreate(**data)

        assert request.name == data["name"]

    else:

        with pytest.raises(ValidationError) as error:
            FoodItemCreate(**data)

        assert any(
            detail["loc"] == ("name",)
            for detail in error.value.errors()
        )

@pytest.mark.parametrize(
    "field, value",
    [
        ("name", "   "),
        ("category", "   "),
        ("category", "a" * 51),
        ("default_unit", "   "),
        ("default_unit", "a" * 21)
    ]
)
def test_food_item_invalid_text(field, value):
    """
    Test
    1. Blank text and oversized values fail schema validation
    """

    data = sample_food_item_data.copy()
    data[field] = value

    with pytest.raises(ValidationError) as error:
        FoodItemCreate(**data)

    assert any(
        detail["loc"] == (field,)
        for detail in error.value.errors()
    )

# Food storage

def test_food_storage_create():
    """
    Test
    1. Valid storage data passes schema validation
    2. Quantity is converted to Decimal
    3. Optional fields receive their defaults
    """

    request = FoodStorageCreate(**sample_food_storage_data)

    assert request.fooditem_id == sample_food_storage_data["fooditem_id"]
    assert request.current_quantity == Decimal("500")
    assert request.unit == "g"
    assert request.is_opened is False
    assert request.food_state == "RAW"
    assert request.is_leftover is False
    assert request.storage_location is None

def test_food_storage_explicit_values():
    """
    Test
    1. Optional fields accept explicitly supplied values
    2. Unit and storage location have surrounding whitespace removed
    """

    data = sample_food_storage_data.copy()
    data.update({
        "unit": "  g  ",
        "is_opened": True,
        "food_state": "COOKED",
        "is_leftover": True,
        "storage_location": "  Fridge  "
    })

    request = FoodStorageCreate(**data)

    assert request.unit == "g"
    assert request.is_opened is True
    assert request.food_state == "COOKED"
    assert request.is_leftover is True
    assert request.storage_location == "Fridge"

@pytest.mark.parametrize(
    "quantity, accepted",
    [
        ("-1", False),
        ("0", False),
        ("0.01", True),
        ("1.5", True),
        ("9999999999.99", True),
        ("10000000000", False),
        ("0.001", False),
        ("NaN", False),
        ("Infinity", False)
    ]
)
def test_food_storage_quantity(quantity, accepted):
    """
    Test
    1. Quantity must be positive and finite
    2. Quantity fits NUMERIC(12, 2)
    3. Fractional quantities are accepted
    """

    data = sample_food_storage_data.copy()
    data["current_quantity"] = quantity

    if accepted:

        request = FoodStorageCreate(**data)

        assert request.current_quantity == Decimal(quantity)

    else:

        with pytest.raises(ValidationError) as error:
            FoodStorageCreate(**data)

        assert any(
            detail["loc"] == ("current_quantity",)
            for detail in error.value.errors()
        )

@pytest.mark.parametrize(
    "field, value",
    [
        ("fooditem_id", "invalid-uuid"),
        ("unit", "   "),
        ("unit", "a" * 21),
        ("food_state", "FROZEN"),
        ("storage_location", "   "),
        ("storage_location", "a" * 101)
    ]
)
def test_food_storage_invalid_field(field, value):
    """
    Test
    1. Invalid field values fail schema validation
    """

    data = sample_food_storage_data.copy()
    data[field] = value

    with pytest.raises(ValidationError) as error:
        FoodStorageCreate(**data)

    assert any(
        detail["loc"] == (field,)
        for detail in error.value.errors()
    )
    
# Food allocation

def test_food_allocation_create():
    """
    Test
    1. Valid allocation data passes schema validation
    2. Quantity is converted to Decimal
    """

    request = FoodAllocationCreate(**sample_food_allocation_data)

    assert request.storage_id == sample_food_allocation_data["storage_id"]
    assert request.allocated_quantity == Decimal("200")

@pytest.mark.parametrize(
    "quantity, accepted",
    [
        ("-1", False),
        ("0", False),
        ("0.01", True),
        ("1.5", True),
        ("9999999999.99", True),
        ("10000000000", False),
        ("0.001", False),
        ("NaN", False),
        ("Infinity", False),
        ("-Infinity", False)
    ]
)
def test_food_allocation_quantity(quantity, accepted):
    """
    Test
    1. Allocated quantity must be positive and finite
    2. Allocated quantity fits NUMERIC(12, 2)
    3. Fractional quantities are accepted
    """

    data = sample_food_allocation_data.copy()
    data["allocated_quantity"] = quantity

    if accepted:

        request = FoodAllocationCreate(**data)

        assert request.allocated_quantity == Decimal(quantity)

    else:

        with pytest.raises(ValidationError) as error:
            FoodAllocationCreate(**data)

        assert any(
            detail["loc"] == ("allocated_quantity",)
            for detail in error.value.errors()
        )

def test_food_allocation_invalid_storage_id():
    """
    Test
    1. Invalid storage ID fails schema validation
    """

    data = sample_food_allocation_data.copy()
    data["storage_id"] = "invalid-uuid"

    with pytest.raises(ValidationError) as error:
        FoodAllocationCreate(**data)

    assert any(
        detail["loc"] == ("storage_id",)
        for detail in error.value.errors()
    )

# Fields controlled by the backend

@pytest.mark.parametrize(
    "schema, sample_data, field, value",
    [
        (
            FoodItemCreate,
            sample_food_item_data,
            "scope_household_id",
            str(uuid4())
        ),
        (
            FoodStorageCreate,
            sample_food_storage_data,
            "household_id",
            str(uuid4())
        ),
        (
            FoodStorageCreate,
            sample_food_storage_data,
            "status",
            "CONSUMED"
        ),
        (
            FoodStorageCreate,
            sample_food_storage_data,
            "allocated_quantity",
            "100"
        ),
        (
            FoodAllocationCreate,
            sample_food_allocation_data,
            "allocation_id",
            str(uuid4())
        ),
        (
            FoodAllocationCreate,
            sample_food_allocation_data,
            "household_id",
            str(uuid4())
        ),
        (
            FoodAllocationCreate,
            sample_food_allocation_data,
            "meal_id",
            str(uuid4())
        ),
        (
            FoodAllocationCreate,
            sample_food_allocation_data,
            "status",
            "RELEASED"
        ),
        (
            FoodAllocationCreate,
            sample_food_allocation_data,
            "created_at",
            "2026-10-20T00:00:00Z"
        ),
        (
            FoodAllocationCreate,
            sample_food_allocation_data,
            "updated_at",
            "2026-10-20T00:00:00Z"
        )
    ]
)
def test_food_rejects_backend_controlled_fields(
    schema,
    sample_data,
    field,
    value
):
    """
    Test
    1. Backend-controlled fields cannot be supplied in the request body
    """

    data = sample_data.copy()
    data[field] = value

    with pytest.raises(ValidationError) as error:
        schema(**data)

    assert any(
        detail["loc"] == (field,) and detail["type"] == "extra_forbidden"
        for detail in error.value.errors()
    )
