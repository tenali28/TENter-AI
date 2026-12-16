
import uuid

from fastapi.testclient import TestClient

from backend.api.main import app
from backend.core.config import settings


client = TestClient(app)

API_PREFIX = settings.API_PREFIX


def create_test_user():
    email = f"password-{uuid.uuid4().hex}@example.com"
    password = "StrongPassword123!"

    registration = client.post(
        f"{API_PREFIX}/auth/register",
        json={
            "email": email,
            "full_name": "Password Test",
            "password": password
        }
    )

    assert registration.status_code == 201

    login = client.post(
        f"{API_PREFIX}/auth/login",
        json={
            "email": email,
            "password": password
        }
    )

    assert login.status_code == 200

    return email, password, login.json()["access_token"]


def test_password_change_successfully():
    email, old_password, token = create_test_user()
    new_password = "NewStrongPassword456!"

    response = client.patch(
        f"{API_PREFIX}/auth/password",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "current_password": old_password,
            "new_password": new_password
        }
    )

    assert response.status_code == 200
    assert "successfully" in response.json()["message"]

    old_login = client.post(
        f"{API_PREFIX}/auth/login",
        json={
            "email": email,
            "password": old_password
        }
    )

    assert old_login.status_code == 401

    new_login = client.post(
        f"{API_PREFIX}/auth/login",
        json={
            "email": email,
            "password": new_password
        }
    )

    assert new_login.status_code == 200


def test_old_token_is_invalid_after_password_change():
    _, old_password, token = create_test_user()

    response = client.patch(
        f"{API_PREFIX}/auth/password",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "current_password": old_password,
            "new_password": "AnotherStrongPassword456!"
        }
    )

    assert response.status_code == 200

    profile = client.get(
        f"{API_PREFIX}/auth/me",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert profile.status_code == 401


def test_password_change_with_incorrect_current_password():
    _, _, token = create_test_user()

    response = client.patch(
        f"{API_PREFIX}/auth/password",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "current_password": "IncorrectPassword123!",
            "new_password": "NewStrongPassword456!"
        }
    )

    assert response.status_code == 400
    assert response.json()["error"] == "INCORRECT_CURRENT_PASSWORD"


def test_password_change_rejects_same_password():
    _, password, token = create_test_user()

    response = client.patch(
        f"{API_PREFIX}/auth/password",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "current_password": password,
            "new_password": password
        }
    )

    assert response.status_code == 400
    assert response.json()["error"] == "PASSWORD_UNCHANGED"


def test_password_change_rejects_short_new_password():
    _, password, token = create_test_user()

    response = client.patch(
        f"{API_PREFIX}/auth/password",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "current_password": password,
            "new_password": "short"
        }
    )

    assert response.status_code == 422


def test_password_change_requires_authentication():
    response = client.patch(
        f"{API_PREFIX}/auth/password",
        json={
            "current_password": "StrongPassword123!",
            "new_password": "NewStrongPassword456!"
        }
    )

    assert response.status_code == 401

