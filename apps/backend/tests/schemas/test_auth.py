import pytest
from pydantic import ValidationError

from app.schemas.auth import RegisterRequest

sample_register_data = {
    "email": "noel@northumbria.ac.uk",
    "display_name": "Noel",
    "password": "test-password"
}

# Register Request

def test_register_request():
    """
    Test
    1. Valid registration data passes schema validation
    """

    request = RegisterRequest(**sample_register_data)

    assert request.email == "noel@northumbria.ac.uk"
    assert request.display_name == "Noel"
    assert request.password == "test-password"

@pytest.mark.parametrize(
    "field",
    ["email", "display_name", "password"]
)
def test_register_missing_required_field(field):
    """
    Test
    1. Missing required field will fail the registration
    """

    data = sample_register_data.copy()
    del data[field]

    with pytest.raises(ValidationError) as error:
        RegisterRequest(**data)

    assert any(
        detail["loc"] == (field,)
        for detail in error.value.errors()
    )
    
@pytest.mark.parametrize(
    "field",
    ["email", "display_name", "password"]
)
def test_register_null_required_field(field):
    """
    Test
    1. Required fields cannot be null
    """

    data = sample_register_data.copy()
    data[field] = None

    with pytest.raises(ValidationError) as error:
        RegisterRequest(**data)

    assert any(
        detail["loc"] == (field,)
        for detail in error.value.errors()
    )

def test_register_unexpected_field():
    """
    Test
    1. Entering unexpected field will fail the registration
    """

    data = sample_register_data.copy()
    data["unexpected_field"] = "value"

    with pytest.raises(ValidationError) as error:
        RegisterRequest(**data)

    assert any(
        detail["loc"] == ("unexpected_field",)
        and detail["type"] == "extra_forbidden"
        for detail in error.value.errors()
    )
        
# Email

@pytest.mark.parametrize(
    "email",
    ["", "not-an-email", "noel@", "@northumbria.ac.uk"]
)
def test_register_invalid_email(email):
    """
    Test
    1. Invalid email will not pass the validation
    """

    data = sample_register_data.copy()
    data["email"] = email

    with pytest.raises(ValidationError) as error:
        RegisterRequest(**data)

    assert any(
        detail["loc"] == ("email",)
        for detail in error.value.errors()
    )

def test_register_email_normalization():
    """
    Test
    1. Email normalization works as expected
    """

    data = sample_register_data.copy()
    data["email"] = "NOEL@northumbria.ac.uk"

    request = RegisterRequest(**data)

    assert request.email == "noel@northumbria.ac.uk"
    
# Password

@pytest.mark.parametrize(
    "length, accepted",
    [
        (0, False),
        (7, False),
        (8, True),
        (9, True),
        (64, True),
        (127, True),
        (128, True),
        (129, False)
    ]
)
def test_register_password_length(length, accepted):
    """
    Test
    1. Password length boundaries are enforced
    2. A representative valid length is accepted
    """

    data = sample_register_data.copy()
    data["password"] = "a" * length

    if accepted:
        
        request = RegisterRequest(**data)

        assert request.password == data["password"]

    else:
        
        with pytest.raises(ValidationError) as error:
            RegisterRequest(**data)

        assert any(
            detail["loc"] == ("password",)
            for detail in error.value.errors()
        )
        
# Display Name

@pytest.mark.parametrize(
    "display_name, expected",
    [
        ("N", "N"),
        ("a" * 100, "a" * 100),
        ("  Noel  ", "Noel"),
        ("Noel Chan", "Noel Chan")
    ]
)
def test_register_valid_display_name(display_name, expected):
    """
    Test
    1. Display name length boundaries pass validation
    2. Leading and trailing whitespace is removed
    3. Spaces within the name are preserved
    """
    
    data = sample_register_data.copy()
    data["display_name"] = display_name

    request = RegisterRequest(**data)

    assert request.display_name == expected

@pytest.mark.parametrize(
    "display_name",
    ["", "   ", "a" * 101]
)
def test_register_invalid_display_name(display_name):
    """
    Test
    1. Empty, whitespace-only and overly long names fail validation
    """

    data = sample_register_data.copy()
    data["display_name"] = display_name

    with pytest.raises(ValidationError) as error:
        RegisterRequest(**data)

    assert any(
        detail["loc"] == ("display_name",)
        for detail in error.value.errors()
    )