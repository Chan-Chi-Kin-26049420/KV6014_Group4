import pytest
from fastapi.routing import APIRoute, iter_route_contexts

from app.api.dependencies import get_household_member, get_household_owner
from app.auth.backend import current_active_user
from app.main import app

separately_handled_operations = {
    ("GET", "/health"),
    ("GET", "/health/db"),
    ("POST", "/auth/register"),
    ("POST", "/auth/login"),
    ("POST", "/auth/logout"),
    ("GET", "/auth/providers"),
    ("GET", "/auth/github/start"),
    ("GET", "/auth/github/callback"),
    ("POST", "/auth/github/session")
}

protected_operations = []

for route in iter_route_contexts(app.routes):

    if not isinstance(route.original_route, APIRoute):
        continue

    for method in route.methods:

        if (method, route.path) not in separately_handled_operations:
            protected_operations.append(
                pytest.param(method, route, id = f"{method} {route.path}")
            )

# Read

@pytest.mark.parametrize("method, route", protected_operations)
def test_application_route_authentication_policy(method, route):
    """
    Test
    1. Every business route has the shared authentication guard.
    2. Household features require membership and household edits require ownership.
    """

    declared_dependencies = [
        declared_dependency.dependency
        for declared_dependency in route.dependencies
    ]

    assert current_active_user in declared_dependencies, f"{method} {route.path} has no authentication requirement"

    if "{household_id}" in route.path:

        if method == "PATCH" and route.path == "/households/{household_id}":
            expected_guard = get_household_owner
        else:
            expected_guard = get_household_member

        assert expected_guard in declared_dependencies, f"{method} {route.path} has no household requirement"
