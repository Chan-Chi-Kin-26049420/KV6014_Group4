from uuid import UUID, uuid4

import pytest

# Add @pytest.mark.anyio to all tests for async
pytestmark = pytest.mark.anyio

# Record attendance

@pytest.mark.parametrize(
    "attendance_status",
    [
        "ATTENDING",
        "NOT_ATTENDING"
    ]
)
async def test_record_meal_attendance(
    client,
    db_connection,
    authenticated_user,
    created_household,
    created_meal,
    attendance_status
):
    """
    Test
    1. A member can submit either attendance status
    2. Attendance is stored for the authenticated user and selected meal
    """

    response = await client.put(
        f"/households/{created_household['household_id']}"
        f"/meals/{created_meal['meal_id']}/attendance/me",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" },
        json = { "attendance_status": attendance_status }
    )

    assert response.status_code == 200

    body = response.json()

    assert body["household_id"] == created_household["household_id"]
    assert body["meal_id"] == created_meal["meal_id"]
    assert body["user_id"] == str(authenticated_user["user_id"])
    assert body["attendance_status"] == attendance_status

    record = await db_connection.fetchrow(
        """
        SELECT *
        FROM meal_attendance
        WHERE household_id = $1 AND meal_id = $2 AND user_id = $3
        """,
        UUID(created_household["household_id"]),
        UUID(created_meal["meal_id"]),
        authenticated_user["user_id"]
    )

    assert record is not None
    assert record["household_id"] == UUID(created_household["household_id"])
    assert record["meal_id"] == UUID(created_meal["meal_id"])
    assert record["user_id"] == authenticated_user["user_id"]
    assert record["attendance_status"] == attendance_status

@pytest.mark.parametrize(
    "attendance_status",
    [
        "ATTENDING",
        "NOT_ATTENDING"
    ]
)
async def test_update_meal_attendance(
    client,
    db_connection,
    authenticated_user,
    created_household,
    created_meal,
    created_meal_attendance,
    attendance_status
):
    """
    Test
    1. A member can repeat or change their attendance response
    2. Updating preserves the original creation time
    3. Repeated submissions do not create duplicate records
    """

    meal_id = UUID(created_meal["meal_id"])
    user_id = authenticated_user["user_id"]

    record_before = await db_connection.fetchrow(
        """
        SELECT *
        FROM meal_attendance
        WHERE meal_id = $1 AND user_id = $2
        """,
        meal_id,
        user_id
    )

    assert record_before is not None

    response = await client.put(
        f"/households/{created_household['household_id']}"
        f"/meals/{created_meal['meal_id']}/attendance/me",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" },
        json = { "attendance_status": attendance_status }
    )

    assert response.status_code == 200
    assert response.json()["attendance_status"] == attendance_status

    records = await db_connection.fetch(
        """
        SELECT *
        FROM meal_attendance
        WHERE meal_id = $1 AND user_id = $2
        """,
        meal_id,
        user_id
    )

    assert len(records) == 1
    assert records[0]["attendance_status"] == attendance_status
    assert records[0]["created_at"] == record_before["created_at"]
    assert records[0]["updated_at"] >= record_before["updated_at"]

# Read attendance

async def test_get_my_meal_attendance_before_response(
    client,
    authenticated_user,
    created_household,
    created_meal
):
    """
    Test
    1. A member who has not responded receives null
    2. No response is not treated as NOT_ATTENDING
    """

    response = await client.get(
        f"/households/{created_household['household_id']}"
        f"/meals/{created_meal['meal_id']}/attendance/me",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" }
    )

    assert response.status_code == 200
    assert response.json() is None

async def test_get_my_meal_attendance(
    client,
    authenticated_user,
    created_household,
    created_meal,
    created_meal_attendance
):
    """
    Test
    1. A member can retrieve their submitted attendance response
    """

    response = await client.get(
        f"/households/{created_household['household_id']}"
        f"/meals/{created_meal['meal_id']}/attendance/me",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" }
    )

    assert response.status_code == 200

    body = response.json()

    assert body["household_id"] == created_household["household_id"]
    assert body["meal_id"] == created_meal["meal_id"]
    assert body["user_id"] == str(authenticated_user["user_id"])
    assert body["attendance_status"] == "ATTENDING"

async def test_get_meal_attendance_before_responses(
    client,
    authenticated_user,
    created_household,
    created_meal
):
    """
    Test
    1. A meal without attendance responses returns an empty list
    """

    response = await client.get(
        f"/households/{created_household['household_id']}"
        f"/meals/{created_meal['meal_id']}/attendance",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" }
    )

    assert response.status_code == 200
    assert response.json() == []

async def test_get_meal_attendance(
    client,
    authenticated_user,
    created_household,
    created_meal,
    created_meal_attendance
):
    """
    Test
    1. The meal attendance list includes submitted responses
    """

    response = await client.get(
        f"/households/{created_household['household_id']}"
        f"/meals/{created_meal['meal_id']}/attendance",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" }
    )

    assert response.status_code == 200

    body = response.json()

    assert len(body) == 1
    assert body[0]["household_id"] == created_household["household_id"]
    assert body[0]["meal_id"] == created_meal["meal_id"]
    assert body[0]["user_id"] == str(authenticated_user["user_id"])
    assert body[0]["attendance_status"] == "ATTENDING"

# Meal status

@pytest.mark.parametrize(
    "meal_status",
    [
        "COMPLETED",
        "CANCELLED"
    ]
)
async def test_update_meal_attendance_requires_planned_meal(
    client,
    db_connection,
    authenticated_user,
    created_household,
    created_meal,
    created_meal_attendance,
    meal_status
):
    """
    Test
    1. Completed and cancelled meals reject attendance updates
    2. A rejected update leaves the existing response unchanged
    """

    meal_id = UUID(created_meal["meal_id"])
    user_id = authenticated_user["user_id"]

    await db_connection.execute(
        """
        UPDATE meals
        SET status = $2
        WHERE meal_id = $1
        """,
        meal_id,
        meal_status
    )

    record_before = await db_connection.fetchrow(
        """
        SELECT *
        FROM meal_attendance
        WHERE meal_id = $1 AND user_id = $2
        """,
        meal_id,
        user_id
    )

    assert record_before is not None

    response = await client.put(
        f"/households/{created_household['household_id']}"
        f"/meals/{created_meal['meal_id']}/attendance/me",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" },
        json = { "attendance_status": "NOT_ATTENDING" }
    )

    assert response.status_code == 409
    assert response.json()["detail"] == (
        "Attendance can only be updated for a planned meal"
    )

    record_after = await db_connection.fetchrow(
        """
        SELECT *
        FROM meal_attendance
        WHERE meal_id = $1 AND user_id = $2
        """,
        meal_id,
        user_id
    )

    assert record_after == record_before

@pytest.mark.parametrize(
    "meal_status",
    [
        "COMPLETED",
        "CANCELLED"
    ]
)
@pytest.mark.parametrize(
    "resource",
    [
        "attendance/me",
        "attendance"
    ]
)
async def test_get_meal_attendance_after_meal_closed(
    client,
    db_connection,
    authenticated_user,
    created_household,
    created_meal,
    created_meal_attendance,
    meal_status,
    resource
):
    """
    Test
    1. Attendance remains readable after a meal is completed or cancelled
    """

    await db_connection.execute(
        """
        UPDATE meals
        SET status = $2
        WHERE meal_id = $1
        """,
        UUID(created_meal["meal_id"]),
        meal_status
    )

    response = await client.get(
        f"/households/{created_household['household_id']}"
        f"/meals/{created_meal['meal_id']}/{resource}",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" }
    )

    assert response.status_code == 200

    body = response.json()

    if resource == "attendance":
        assert len(body) == 1
        body = body[0]

    assert body["meal_id"] == created_meal["meal_id"]
    assert body["user_id"] == str(authenticated_user["user_id"])
    assert body["attendance_status"] == "ATTENDING"

# Household isolation

@pytest.mark.parametrize(
    "method, resource",
    [
        ("PUT", "attendance/me"),
        ("GET", "attendance/me"),
        ("GET", "attendance")
    ]
)
@pytest.mark.parametrize(
    "meal_source",
    [
        "missing",
        "another_household"
    ]
)
async def test_meal_attendance_requires_meal_in_household(
    client,
    db_connection,
    authenticated_user,
    created_household,
    another_household_meal,
    method,
    resource,
    meal_source
):
    """
    Test
    1. Missing meals return 404
    2. Meals belonging to another household return 404
    3. Rejected requests do not create attendance records
    """

    meal_id = (
        str(uuid4())
        if meal_source == "missing"
        else another_household_meal["meal_id"]
    )

    response = await client.request(
        method,
        f"/households/{created_household['household_id']}"
        f"/meals/{meal_id}/{resource}",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" },
        json = (
            {"attendance_status": "ATTENDING"}
            if method == "PUT" else None
        )
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Meal not found"

    count = await db_connection.fetchval(
        "SELECT COUNT(*) FROM meal_attendance"
    )

    assert count == 0

# Membership

@pytest.mark.parametrize(
    "method, resource",
    [
        ("PUT", "attendance/me"),
        ("GET", "attendance/me"),
        ("GET", "attendance")
    ]
)
async def test_meal_attendance_rejects_non_member(
    client,
    db_connection,
    another_user,
    created_household,
    created_meal,
    method,
    resource
):
    """
    Test
    1. Users outside the household cannot submit or read attendance
    2. Rejected requests do not create attendance records
    """

    response = await client.request(
        method,
        f"/households/{created_household['household_id']}"
        f"/meals/{created_meal['meal_id']}/{resource}",
        headers = { "Authorization": f"Bearer {another_user['token']}" },
        json = (
            {"attendance_status": "ATTENDING"}
            if method == "PUT" else None
        )
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Active household membership required"

    count = await db_connection.fetchval(
        "SELECT COUNT(*) FROM meal_attendance"
    )

    assert count == 0

@pytest.mark.parametrize(
    "method, resource",
    [
        ("PUT", "attendance/me"),
        ("GET", "attendance/me"),
        ("GET", "attendance")
    ]
)
async def test_meal_attendance_rejects_inactive_member(
    client,
    db_connection,
    authenticated_user,
    created_household,
    created_meal,
    method,
    resource
):
    """
    Test
    1. Inactive household members cannot submit or read attendance
    2. Rejected requests do not create attendance records
    """

    await db_connection.execute(
        """
        UPDATE household_memberships
        SET status = 'INACTIVE'
        WHERE household_id = $1 AND user_id = $2
        """,
        UUID(created_household["household_id"]),
        authenticated_user["user_id"]
    )

    response = await client.request(
        method,
        f"/households/{created_household['household_id']}"
        f"/meals/{created_meal['meal_id']}/{resource}",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" },
        json = (
            {"attendance_status": "ATTENDING"}
            if method == "PUT" else None
        )
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Active household membership required"

    count = await db_connection.fetchval(
        "SELECT COUNT(*) FROM meal_attendance"
    )

    assert count == 0

# Authentication

@pytest.mark.parametrize(
    "token",
    [
        None,
        "invalid-token"
    ]
)
@pytest.mark.parametrize(
    "method, resource",
    [
        ("PUT", "attendance/me"),
        ("GET", "attendance/me"),
        ("GET", "attendance")
    ]
)
async def test_meal_attendance_requires_authentication(
    client,
    db_connection,
    created_household,
    created_meal,
    token,
    method,
    resource
):
    """
    Test
    1. Missing and invalid tokens are rejected
    2. Unauthenticated requests do not create attendance records
    """

    headers = {}

    if token is not None:
        headers["Authorization"] = f"Bearer {token}"

    response = await client.request(
        method,
        f"/households/{created_household['household_id']}"
        f"/meals/{created_meal['meal_id']}/{resource}",
        headers = headers,
        json = (
            {"attendance_status": "ATTENDING"}
            if method == "PUT" else None
        )
    )

    assert response.status_code == 401

    count = await db_connection.fetchval(
        "SELECT COUNT(*) FROM meal_attendance"
    )

    assert count == 0

# Request validation

async def test_meal_attendance_cannot_submit_for_another_user(
    client,
    db_connection,
    authenticated_user,
    another_user,
    created_household,
    created_meal
):
    """
    Test
    1. The request body cannot specify another user's identity
    2. A rejected request does not create attendance records
    """

    response = await client.put(
        f"/households/{created_household['household_id']}"
        f"/meals/{created_meal['meal_id']}/attendance/me",
        headers = { "Authorization": f"Bearer {authenticated_user['token']}" },
        json = {
            "attendance_status": "ATTENDING",
            "user_id": str(another_user["user_id"])
        }
    )

    assert response.status_code == 422

    assert any(
        detail["loc"] == ["body", "user_id"] and detail["type"] == "extra_forbidden"
        for detail in response.json()["detail"]
    )

    count = await db_connection.fetchval(
        "SELECT COUNT(*) FROM meal_attendance"
    )

    assert count == 0
