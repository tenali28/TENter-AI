
import uuid
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.api.main import app
from backend.authentication.dependencies import get_current_user
from backend.authentication.roles import UserRole
from backend.core.config import settings
from backend.database.base import Base
from backend.database.models import User
from backend.database.session import get_db
from backend.api.routes import agents as agent_routes


API_PREFIX = settings.API_PREFIX


@pytest.fixture
def client():
    original_overrides = app.dependency_overrides.copy()

    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    Base.metadata.create_all(bind=engine)

    TestingSessionLocal = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
    )

    db = TestingSessionLocal()

    users = {
        "admin": User(
            id=uuid.uuid4(),
            email="admin@test.com",
            full_name="Test Admin",
            hashed_password="test-password",
            role=UserRole.ADMIN,
        ),
        "analyst": User(
            id=uuid.uuid4(),
            email="analyst@test.com",
            full_name="Test Analyst",
            hashed_password="test-password",
            role=UserRole.ANALYST,
        ),
        "employee": User(
            id=uuid.uuid4(),
            email="employee@test.com",
            full_name="Test Employee",
            hashed_password="test-password",
            role=UserRole.EMPLOYEE,
        ),
    }

    db.add_all(users.values())
    db.commit()
    db.close()

    current_user = {
        "value": users["admin"]
    }

    def override_get_db():
        session = TestingSessionLocal()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = (
        lambda: current_user["value"]
    )

    try:
        with TestClient(app) as test_client:
            test_client.current_test_user = current_user
            test_client.test_users = users
            yield test_client
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(original_overrides)

        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def make_plan(request):
    return {
        "plan_id": str(uuid.uuid4()),
        "request_summary": request,
        "intent": "Incident creation",
        "proposed_actions": [
            {
                "action": (
                    "Create an incident record for the reported issue."
                ),
                "reason": (
                    "The reported issue requires an incident record."
                ),
                "requires_approval": True,
            }
        ],
        "missing_information": [],
        "requires_human_approval": True,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "status": "PENDING_APPROVAL",
    }


def generate_mock_plan(monkeypatch):
    monkeypatch.setattr(
        agent_routes,
        "generate_plan",
        make_plan,
    )


def create_plan(
    client,
    request="Employees cannot access company email.",
):
    return client.post(
        f"{API_PREFIX}/agents/plans",
        json={"request": request},
    )


def test_generate_and_list_pending_plan(client, monkeypatch):
    generate_mock_plan(monkeypatch)

    response = create_plan(client)

    assert response.status_code == 201

    plan = response.json()["plan"]

    assert plan["status"] == "PENDING_APPROVAL"
    assert plan["requires_human_approval"] is True
    assert response.json()["storage"] == "Neon PostgreSQL"

    pending_response = client.get(
        f"{API_PREFIX}/agents/pending"
    )

    assert pending_response.status_code == 200
    assert pending_response.json()["count"] == 1
    assert (
        pending_response.json()["plans"][0]["plan_id"]
        == plan["plan_id"]
    )


def test_approved_plan_can_be_executed_once(client, monkeypatch):
    generate_mock_plan(monkeypatch)

    create_response = create_plan(client)
    assert create_response.status_code == 201

    plan_id = create_response.json()["plan"]["plan_id"]

    approval_response = client.post(
        f"{API_PREFIX}/agents/{plan_id}/approve"
    )

    assert approval_response.status_code == 200
    assert approval_response.json()["plan"]["status"] == "APPROVED"
    assert approval_response.json()["reviewer"] == "Test Admin"
    assert approval_response.json()["execution_performed"] is False

    execution_response = client.post(
        f"{API_PREFIX}/agents/{plan_id}/execute"
    )

    assert execution_response.status_code == 200

    execution = execution_response.json()["execution"]

    assert execution["execution_status"] == "SIMULATED"
    assert execution["execution_mode"] == "MOCK"
    assert execution["real_itsm_action_performed"] is False
    assert (
        execution["action_results"][0]["result"]
        == "SIMULATED_SUCCESS"
    )

    duplicate_response = client.post(
        f"{API_PREFIX}/agents/{plan_id}/execute"
    )

    assert duplicate_response.status_code == 400
    assert "Only approved plans can be executed" in (
        duplicate_response.json()["message"]
    )


def test_rejected_plan_cannot_be_executed(client, monkeypatch):
    generate_mock_plan(monkeypatch)

    create_response = create_plan(client)
    assert create_response.status_code == 201

    plan_id = create_response.json()["plan"]["plan_id"]

    rejection_response = client.post(
        f"{API_PREFIX}/agents/{plan_id}/reject"
    )

    assert rejection_response.status_code == 200
    assert rejection_response.json()["plan"]["status"] == "REJECTED"
    assert rejection_response.json()["reviewer"] == "Test Admin"
    assert rejection_response.json()["execution_performed"] is False

    execution_response = client.post(
        f"{API_PREFIX}/agents/{plan_id}/execute"
    )

    assert execution_response.status_code == 400
    assert (
        execution_response.json()["message"]
        == "Only approved plans can be executed."
    )


def test_employee_cannot_create_agent_plan(client, monkeypatch):
    generate_mock_plan(monkeypatch)

    client.current_test_user["value"] = (
        client.test_users["employee"]
    )

    response = create_plan(client)

    assert response.status_code == 403


def test_analyst_cannot_approve_agent_plan(client, monkeypatch):
    generate_mock_plan(monkeypatch)

    create_response = create_plan(client)
    assert create_response.status_code == 201

    plan_id = create_response.json()["plan"]["plan_id"]

    client.current_test_user["value"] = (
        client.test_users["analyst"]
    )

    response = client.post(
        f"{API_PREFIX}/agents/{plan_id}/approve"
    )

    assert response.status_code == 403


def test_analyst_can_list_pending_plans(client, monkeypatch):
    generate_mock_plan(monkeypatch)

    create_response = create_plan(client)
    assert create_response.status_code == 201

    client.current_test_user["value"] = (
        client.test_users["analyst"]
    )

    response = client.get(
        f"{API_PREFIX}/agents/pending"
    )

    assert response.status_code == 200
    assert response.json()["count"] == 1
