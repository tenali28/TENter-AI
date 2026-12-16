
import uuid

import pytest
from fastapi.testclient import TestClient

from backend.api.main import app
from backend.authentication.roles import UserRole
from backend.authentication.tokens import create_access_token
from backend.core.exceptions import TENterAIException
from backend.database.models.user import User
from backend.database.session import get_db
from backend.services.user_management import (
    update_user_role,
    update_user_status
)


client = TestClient(app)


def create_test_user(role: UserRole):
    db_generator = app.dependency_overrides[get_db]()
    db = next(db_generator)

    try:
        user = User(
            email=f"{role.value}-{uuid.uuid4().hex}@example.com",
            full_name="Admin API Test",
            hashed_password="test-hash",
            role=role
        )

        db.add(user)
        db.commit()
        db.refresh(user)

        user_id = str(user.id)

    finally:
        db_generator.close()

    token = create_access_token(user_id)

    return user_id, token


def test_admin_can_list_users():
    _, token = create_test_user(UserRole.ADMIN)

    response = client.get(
        "/api/v1/admin/users",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200

    users = response.json()

    assert isinstance(users, list)
    assert any(user["role"] == "admin" for user in users)


def test_employee_cannot_list_users():
    _, token = create_test_user(UserRole.EMPLOYEE)

    response = client.get(
        "/api/v1/admin/users",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 403


def test_unauthenticated_user_cannot_list_users():
    response = client.get("/api/v1/admin/users")

    assert response.status_code == 401


def test_admin_user_list_supports_pagination():
    _, token = create_test_user(UserRole.ADMIN)

    response = client.get(
        "/api/v1/admin/users?limit=1&offset=0",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert len(response.json()) <= 1


def test_admin_user_list_rejects_invalid_limit():
    _, token = create_test_user(UserRole.ADMIN)

    response = client.get(
        "/api/v1/admin/users?limit=101",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 422


def test_admin_can_update_user_role():
    admin_id, token = create_test_user(UserRole.ADMIN)
    employee_id, _ = create_test_user(UserRole.EMPLOYEE)

    response = client.patch(
        f"/api/v1/admin/users/{employee_id}/role",
        headers={"Authorization": f"Bearer {token}"},
        json={"role": "analyst"}
    )

    assert response.status_code == 200
    assert response.json()["role"] == "analyst"


def test_admin_can_change_user_role_back():
    admin_id, token = create_test_user(UserRole.ADMIN)
    analyst_id, _ = create_test_user(UserRole.ANALYST)

    response = client.patch(
        f"/api/v1/admin/users/{analyst_id}/role",
        headers={"Authorization": f"Bearer {token}"},
        json={"role": "employee"}
    )

    assert response.status_code == 200
    assert response.json()["role"] == "employee"


def test_admin_cannot_change_own_role():
    admin_id, token = create_test_user(UserRole.ADMIN)

    response = client.patch(
        f"/api/v1/admin/users/{admin_id}/role",
        headers={"Authorization": f"Bearer {token}"},
        json={"role": "employee"}
    )

    assert response.status_code == 400


def test_admin_can_deactivate_user():
    _, token = create_test_user(UserRole.ADMIN)
    employee_id, _ = create_test_user(UserRole.EMPLOYEE)

    response = client.patch(
        f"/api/v1/admin/users/{employee_id}/status",
        headers={"Authorization": f"Bearer {token}"},
        json={"is_active": False}
    )

    assert response.status_code == 200
    assert response.json()["is_active"] is False


def test_admin_can_reactivate_user():
    _, token = create_test_user(UserRole.ADMIN)
    employee_id, _ = create_test_user(UserRole.EMPLOYEE)

    deactivate_response = client.patch(
        f"/api/v1/admin/users/{employee_id}/status",
        headers={"Authorization": f"Bearer {token}"},
        json={"is_active": False}
    )

    assert deactivate_response.status_code == 200

    reactivate_response = client.patch(
        f"/api/v1/admin/users/{employee_id}/status",
        headers={"Authorization": f"Bearer {token}"},
        json={"is_active": True}
    )

    assert reactivate_response.status_code == 200
    assert reactivate_response.json()["is_active"] is True


def test_admin_cannot_deactivate_own_account():
    admin_id, token = create_test_user(UserRole.ADMIN)

    response = client.patch(
        f"/api/v1/admin/users/{admin_id}/status",
        headers={"Authorization": f"Bearer {token}"},
        json={"is_active": False}
    )

    assert response.status_code == 400


def test_employee_cannot_update_user_role():
    _, token = create_test_user(UserRole.EMPLOYEE)
    target_id, _ = create_test_user(UserRole.EMPLOYEE)

    response = client.patch(
        f"/api/v1/admin/users/{target_id}/role",
        headers={"Authorization": f"Bearer {token}"},
        json={"role": "analyst"}
    )

    assert response.status_code == 403


def test_employee_cannot_update_user_status():
    _, token = create_test_user(UserRole.EMPLOYEE)
    target_id, _ = create_test_user(UserRole.EMPLOYEE)

    response = client.patch(
        f"/api/v1/admin/users/{target_id}/status",
        headers={"Authorization": f"Bearer {token}"},
        json={"is_active": False}
    )

    assert response.status_code == 403


def test_last_active_admin_cannot_be_demoted():
    admin_id, _ = create_test_user(UserRole.ADMIN)
    employee_id, _ = create_test_user(UserRole.EMPLOYEE)

    db_generator = app.dependency_overrides[get_db]()
    db = next(db_generator)

    try:
        admins = db.query(User).filter(
            User.role == UserRole.ADMIN,
            User.is_active.is_(True)
        ).all()

        for admin in admins:
            if str(admin.id) != admin_id:
                admin.is_active = False

        db.commit()

        with pytest.raises(TENterAIException) as exc_info:
            update_user_role(
                db=db,
                user_id=uuid.UUID(admin_id),
                new_role=UserRole.EMPLOYEE,
                current_admin_id=uuid.UUID(employee_id)
            )

        assert exc_info.value.status_code == 409

    finally:
        db_generator.close()


def test_last_active_admin_cannot_be_deactivated():
    admin_id, _ = create_test_user(UserRole.ADMIN)
    employee_id, _ = create_test_user(UserRole.EMPLOYEE)

    db_generator = app.dependency_overrides[get_db]()
    db = next(db_generator)

    try:
        admins = db.query(User).filter(
            User.role == UserRole.ADMIN,
            User.is_active.is_(True)
        ).all()

        for admin in admins:
            if str(admin.id) != admin_id:
                admin.is_active = False

        db.commit()

        with pytest.raises(TENterAIException) as exc_info:
            update_user_status(
                db=db,
                user_id=uuid.UUID(admin_id),
                is_active=False,
                current_admin_id=uuid.UUID(employee_id)
            )

        assert exc_info.value.status_code == 409

    finally:
        db_generator.close()

