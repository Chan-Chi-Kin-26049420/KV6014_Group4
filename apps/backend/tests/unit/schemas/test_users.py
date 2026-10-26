from datetime import datetime, timezone
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.models.auth import User
from app.schemas.users import UserResponse, UserUpdate

# Read

def test_user_response():
    """
    Test
    1. UserResponse can read attributes from User object
    2. Serialized ID is named user_id instead of id
    """

    now = datetime.now(timezone.utc)

    user = User(
        user_id = uuid4(),
        email = "noel@northumbria.ac.uk",
        password_hash = "sample-password-hash",
        is_active = True,
        is_superuser = False,
        is_verified = False,
        display_name = "Noel",
        created_at = now,
        updated_at = now
    )

    response = UserResponse.model_validate(user)
    data = response.model_dump(mode = "json", by_alias = True)

    assert data["user_id"] == str(user.user_id)
    assert data["email"] == user.email
    assert data["display_name"] == user.display_name
    assert response.created_at == now
    assert response.updated_at == now

    assert set(data) == {
        "user_id",
        "email",
        "display_name",
        "is_active",
        "is_superuser",
        "is_verified",
        "created_at",
        "updated_at"
    }

# Update

@pytest.mark.parametrize(
    "data, expected",
    [
        (
            {"display_name": "  Noel Chan  "},
            {"display_name": "Noel Chan"}
        ),
        (
            {"email": "NOEL@northumbria.ac.uk"},
            {"email": "noel@northumbria.ac.uk"}
        ),
        (
            {"password": "new-password"},
            {"password": "new-password"}
        ),
        (
            {
                "display_name": "Noel",
                "email": "noel@northumbria.ac.uk"
            },
            {
                "display_name": "Noel",
                "email": "noel@northumbria.ac.uk"
            }
        )
    ]
)
def test_user_update(data, expected):
    """
    Test
    1. User update can accept individual or multiple fields
    2. Display name and email are normalized
    3. The update dictionary contains only the supplied fields
    """

    request = UserUpdate(**data)

    assert request.create_update_dict() == expected

def test_user_update_empty():
    """
    Test
    1. An empty update fails schema validation
    """

    with pytest.raises(ValidationError):
        UserUpdate()

@pytest.mark.parametrize(
    "field",
    ["email", "display_name", "password"]
)
def test_user_update_null(field):
    """
    Test
    1. Explicit null is rejected even when other valid update fields are present
    2. Rejection comes from the model's null rule, not empty-update or field-format validation
    """

    data = {
        "email": "noel@northumbria.ac.uk",
        "display_name": "Noel",
        "password": "new-password"
    }
    data[field] = None

    with pytest.raises(ValidationError) as error:
        UserUpdate(**data)

    errors = error.value.errors()

    assert len(errors) == 1
    assert errors[0]["loc"] == ()
    assert errors[0]["type"] == "value_error"
    assert errors[0]["msg"] == "Value error, Update fields cannot be null"
    assert errors[0]["input"][field] is None

def test_user_update_unexpected_field():
    """
    Test
    1. Unexpected fields fail schema validation
    """

    with pytest.raises(ValidationError) as error:
        UserUpdate(unexpected_field = "value")

    assert any(
        detail["loc"] == ("unexpected_field",) and detail["type"] == "extra_forbidden"
        for detail in error.value.errors()
    )

def test_user_update_invalid_email():
    """
    Test
    1. Invalid email fails schema validation during updates
    """

    with pytest.raises(ValidationError) as error:
        UserUpdate(email = "not-an-email")

    assert any(
        detail["loc"] == ("email",)
        for detail in error.value.errors()
    )

def test_user_update_invalid_display_name():
    """
    Test
    1. Invalid display names fail schema validation during updates
    """

    with pytest.raises(ValidationError) as error:
        UserUpdate(display_name = "   ")

    assert any(
        detail["loc"] == ("display_name",)
        for detail in error.value.errors()
    )
