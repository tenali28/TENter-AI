
from types import SimpleNamespace

from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from backend.authentication.dependencies import get_current_user
from backend.authentication.permissions import require_roles
from backend.authentication.roles import UserRole


app = FastAPI()


@app.get("/admin")
def admin_endpoint(
    current_user=Depends(require_roles(UserRole.ADMIN))
):
    return {
        "email": current_user.email,
        "role": current_user.role.value
    }


@app.get("/analytics")
def analytics_endpoint(
    current_user=Depends(
        require_roles(UserRole.ADMIN, UserRole.ANALYST)
    )
):
    return {
        "email": current_user.email,
        "role": current_user.role.value
    }


def create_client(role: UserRole):
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(
        email="test@example.com",
        role=role
    )

    return TestClient(app)


def test_admin_can_access_admin_endpoint():
    client = create_client(UserRole.ADMIN)

    response = client.get("/admin")

    assert response.status_code == 200
    assert response.json()["role"] == "admin"


def test_employee_cannot_access_admin_endpoint():
    client = create_client(UserRole.EMPLOYEE)

    response = client.get("/admin")

    assert response.status_code == 403


def test_analyst_cannot_access_admin_endpoint():
    client = create_client(UserRole.ANALYST)

    response = client.get("/admin")

    assert response.status_code == 403


def test_analyst_can_access_analytics_endpoint():
    client = create_client(UserRole.ANALYST)

    response = client.get("/analytics")

    assert response.status_code == 200
    assert response.json()["role"] == "analyst"


def test_employee_cannot_access_analytics_endpoint():
    client = create_client(UserRole.EMPLOYEE)

    response = client.get("/analytics")

    assert response.status_code == 403


def test_admin_can_access_analytics_endpoint():
    client = create_client(UserRole.ADMIN)

    response = client.get("/analytics")

    assert response.status_code == 200
    assert response.json()["role"] == "admin"
