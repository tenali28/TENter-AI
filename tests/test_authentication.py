
import uuid

from fastapi.testclient import TestClient

from backend.api.main import app
from backend.core.config import settings


client = TestClient(app)


def create_test_user():
    email = f"auth-{uuid.uuid4().hex}@example.com"
    password = "StrongPassword123!"

    registration = client.post(
        f"{settings.API_PREFIX}/auth/register",
        json={
            "email": email,
            "full_name": "Authentication Test",
            "password": password
        }
    )

    assert registration.status_code == 201

    login = client.post(
        f"{settings.API_PREFIX}/auth/login",
        json={
            "email": email,
            "password": password
        }
    )

    assert login.status_code == 200

    return email, login.json()["access_token"]


def test_profile_without_token():
    response = client.get(
        f"{settings.API_PREFIX}/auth/me"
    )

    assert response.status_code == 401


def test_profile_with_valid_token():
    email, token = create_test_user()

    response = client.get(
        f"{settings.API_PREFIX}/auth/me",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["email"] == email
    assert data["full_name"] == "Authentication Test"
    assert "id" in data
    assert "hashed_password" not in data


def test_profile_with_invalid_token():
    response = client.get(
        f"{settings.API_PREFIX}/auth/me",
        headers={
            "Authorization": "Bearer invalid.token.value"
        }
    )

    assert response.status_code == 401
