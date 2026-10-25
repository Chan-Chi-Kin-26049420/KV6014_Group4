from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.schemas.households.households import HouseholdCreate, HouseholdUpdate
from app.schemas.households.invitations import HouseholdInvitationCreate

sample_household_data = {
    "display_name": "Noel's Household"
}

# Create

# Household

def test_household_create():
    """
    Test
    1. Valid household data passes schema validation
    """

    request = HouseholdCreate(**sample_household_data)

    assert request.display_name == "Noel's Household"

def test_household_name_normalization():
    """
    Test
    1. Leading and trailing whitespace is removed
    2. Internal spaces are preserved
    """

    request = HouseholdCreate(
        display_name = "  Noel's  Household  "
    )

    assert request.display_name == "Noel's  Household"

@pytest.mark.parametrize(
    "length, accepted",
    [
        (0, False),
        (1, True),
        (100, True),
        (101, False)
    ]
)
def test_household_name_length(length, accepted):
    """
    Test
    1. Household name length boundaries are enforced
    """

    data = sample_household_data.copy()
    data["display_name"] = "a" * length

    if accepted:

        request = HouseholdCreate(**data)

        assert request.display_name == data["display_name"]

    else:

        with pytest.raises(ValidationError) as error:
            HouseholdCreate(**data)

        assert any(
            detail["loc"] == ("display_name",)
            for detail in error.value.errors()
        )

@pytest.mark.parametrize(
    "data",
    [
        {},
        {"display_name": None},
        {"display_name": "   "}
    ]
)
def test_household_create_invalid_name(data):
    """
    Test
    1. Missing, null and whitespace-only names fail validation
    """

    with pytest.raises(ValidationError) as error:
        HouseholdCreate(**data)

    assert any(
        detail["loc"] == ("display_name",)
        for detail in error.value.errors()
    )

def test_household_create_unexpected_field():
    """
    Test
    1. Unexpected fields fail schema validation
    """

    data = sample_household_data.copy()
    data["unexpected_field"] = "value"

    with pytest.raises(ValidationError) as error:
        HouseholdCreate(**data)

    assert any(
        detail["loc"] == ("unexpected_field",)
        and detail["type"] == "extra_forbidden"
        for detail in error.value.errors()
    )

# Household invitation

def test_household_invitation():
    """
    Test
    1. A valid invitee ID passes schema validation
    2. The UUID string is converted to a UUID object
    """

    invitee_id = uuid4()

    request = HouseholdInvitationCreate(
        invitee_id = str(invitee_id)
    )

    assert request.invitee_id == invitee_id

@pytest.mark.parametrize(
    "data",
    [
        {},
        {"invitee_id": None},
        {"invitee_id": ""},
        {"invitee_id": "not-a-uuid"}
    ]
)
def test_household_invitation_invalid_invitee_id(data):
    """
    Test
    1. Missing, null and invalid invitee IDs fail validation
    """

    with pytest.raises(ValidationError) as error:
        HouseholdInvitationCreate(**data)

    assert any(
        detail["loc"] == ("invitee_id",)
        for detail in error.value.errors()
    )

def test_household_invitation_cannot_set_status():
    """
    Test
    1. The invitation status cannot be supplied in the request
    """

    with pytest.raises(ValidationError) as error:
        HouseholdInvitationCreate(
            invitee_id = uuid4(),
            status = "ACCEPTED"
        )

    assert any(
        detail["loc"] == ("status",) and detail["type"] == "extra_forbidden"
        for detail in error.value.errors()
    )

# Update

# Household

def test_household_update():
    """
    Test
    1. A valid household name can be supplied for an update
    """

    request = HouseholdUpdate(
        display_name = "Updated Household"
    )

    assert request.display_name == "Updated Household"

@pytest.mark.parametrize(
    "data",
    [
        {},
        {"display_name": None},
        {"display_name": "   "}
    ]
)
def test_household_update_invalid_name(data):
    """
    Test
    1. Empty updates, null and whitespace-only names fail validation
    """

    with pytest.raises(ValidationError) as error:
        HouseholdUpdate(**data)

    assert any(
        detail["loc"] == ("display_name",)
        for detail in error.value.errors()
    )

def test_household_update_unexpected_field():
    """
    Test
    1. Unexpected fields fail schema validation during updates
    """

    with pytest.raises(ValidationError) as error:
        HouseholdUpdate(
            display_name = "Updated Household",
            unexpected_field = "value"
        )

    assert any(
        detail["loc"] == ("unexpected_field",)
        and detail["type"] == "extra_forbidden"
        for detail in error.value.errors()
    )
