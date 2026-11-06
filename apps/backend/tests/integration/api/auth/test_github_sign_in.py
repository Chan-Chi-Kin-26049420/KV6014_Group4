from urllib.parse import parse_qs, urlparse

import pytest

from app.services.auth.github import get_github_client

# Add @pytest.mark.anyio to all tests for async
pytestmark = pytest.mark.anyio

class FakeGitHub:
    """ Stands in for GitHub: any code gives the same GitHub account """

    name = "github"

    def __init__(self, email: str = "noel@northumbria.ac.uk", verified: bool = True):

        self.email = email
        self.verified = verified

    async def get_authorization_url(self, redirect_uri, state):

        return f"https://accounts.example/auth?state={state}&redirect_uri={redirect_uri}"

    async def get_access_token(self, code, redirect_uri):

        return {"access_token": f"github-token-{code}", "expires_at": None}

    async def get_profile(self, token):

        return {"id": 1, "login": "noel"}

    async def get_emails(self, token):

        return [
            {"email": "old@northumbria.ac.uk", "primary": False, "verified": True},
            {"email": self.email, "primary": True, "verified": self.verified}
        ]

@pytest.fixture
def github_app(app, settings):

    app.state.settings = settings.model_copy(update = {"github_redirect_url": "http://test/auth/github/callback"})
    app.dependency_overrides[get_github_client] = lambda: FakeGitHub()

    return app

def query(url: str) -> dict:

    return {key: values[0] for key, values in parse_qs(urlparse(url).query).items()}

async def sign_in_with_github(client) -> dict:
    """ Run the browser part: start, GitHub, then the callback; returns where the app is sent """

    response = await client.get("/auth/github/start")

    assert response.status_code == 302, response.text

    state = query(response.headers["location"])["state"]
    response = await client.get("/auth/github/callback", params = {"code": "abc", "state": state})

    assert response.status_code == 302
    assert response.headers["location"].startswith("foodplan://login?")

    return query(response.headers["location"])

# Create

async def test_github_sign_in_creates_account(client, db_connection, github_app):
    """
    Test
    1. GitHub sign-in creates a verified account linked to the GitHub account
    2. The app gets a one-time code it can swap for a session once
    """

    assert (await client.get("/auth/providers")).json() == {"github": True}

    returned = await sign_in_with_github(client)

    assert "code" in returned

    response = await client.post("/auth/github/session", json = {"code": returned["code"]})

    assert response.status_code == 200, response.text

    token = response.json()["access_token"]
    me = await client.get("/users/me", headers = {"Authorization": f"Bearer {token}"})

    assert me.json()["email"] == "noel@northumbria.ac.uk"
    assert me.json()["is_verified"] is True
    assert await db_connection.fetchval("SELECT account_id FROM oauth_accounts") == "1"

    response = await client.post("/auth/github/session", json = {"code": returned["code"]})

    assert response.status_code == 400

async def test_github_callback_checks_browser(client, github_app):
    """
    Test
    1. A callback from a browser that did not start the sign-in is refused
    2. A cancelled or tampered sign-in sends the app back with an error, not a code
    """

    response = await client.get("/auth/github/start")
    state = query(response.headers["location"])["state"]
    client.cookies.clear()

    response = await client.get("/auth/github/callback", params = {"code": "abc", "state": state})

    assert "error" in query(response.headers["location"])

    response = await client.get("/auth/github/callback", params = {"error": "access_denied"})

    assert query(response.headers["location"]) == {"error": "Signing in with GitHub was cancelled."}

    response = await client.get("/auth/github/callback", params = {"code": "abc", "state": "not-a-state"})

    assert "error" in query(response.headers["location"])
