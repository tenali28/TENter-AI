
import uuid
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from ai_engine.agents import (
    agent_planner,
    approval_manager,
    execution_manager,
)
from backend.api.main import app
from backend.api.routes import agents as agent_routes
from backend.authentication.dependencies import get_current_user
from backend.authentication.roles import UserRole
from backend.core.config import settings


API_PREFIX = settings.API_PREFIX


@pytest.fixture
def client(monkeypatch, tmp_path):
    pending_dir = tmp_path / "pending"
    approved_dir = tmp_path / "approved"
    rejected_dir = tmp_path / "rejected"
    results_dir = tmp_path / "execution_results"

    monkeypatch.setattr(
        agent_planner,
        "PENDING_APPROVAL_DIR",
        pending_dir
    )
    monkeypatch.setattr(
        approval_manager,
        "PENDING_DIR",
        pending_dir
    )
    monkeypatch.setattr(
        approval_manager,
        "APPROVED_DIR",
        approved_dir
    )
    monkeypatch.setattr(
        approval_manager,
        "REJECTED_DIR",
        rejected_dir
    )
    monkeypatch.setattr(
        execution_manager,
        "APPROVED_DIR",
        approved_dir
    )
    monkeypatch.setattr(
        execution_manager,
        "EXECUTION_RESULTS_DIR",
        results_dir
    )
    monkeypatch.setattr(
        agent_routes,
        "PENDING_DIR",
        pending_dir
    )

    current_user = {
        "value": SimpleNamespace(
            full_name="Test Admin",
            role=UserRole.ADMIN
        )
    }

    app.dependency_overrides[get_current_user] = (
        lambda: current_user["value"]
    )

    with TestClient(app) as test_client:
        test_client.current_test_user = current_user
        yield test_client

    app.dependency_overrides.pop(get_current_user, None)


def make_plan(request):
    return {
        "plan_id": str(uuid.uuid4()),
        "request_summary": request,
        "intent": "Incident creation",
        "proposed_actions": [
            {
                "action": "Create an incident record for the reported issue.",
                "reason": "The reported issue requires an incident record.",
                "requires_approval": True
            }
        ],
        "missing_information": [],
        "requires_human_approval": True,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "status": "PENDING_APPROVAL"
    }


def generate_mock_plan(monkeypatch):
    monkeypatch.setattr(
        agent_routes,
        "generate_plan",
        make_plan
    )


def create_plan(client, request="Employees cannot access company email."):
    return client.post(
        f"{API_PREFIX}/agents/plans",
        json={"request": request}
    )


def test_generate_and_list_pending_plan(client, monkeypatch):
    generate_mock_plan(monkeypatch)

    response = create_plan(client)

    assert response.status_code == 201

    plan = response.json()["plan"]

    assert plan["status"] == "PENDING_APPROVAL"
    assert plan["requires_human_approval"] is True

    pending_response = client.get(
        f"{API_PREFIX}/agents/pending"
    )

    assert pending_response.status_code == 200
    assert pending_response.json()["count"] == 1
    assert pending_response.json()["plans"][0]["plan_id"] == plan["plan_id"]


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
    assert execution["action_results"][0]["result"] == "SIMULATED_SUCCESS"

    duplicate_response = client.post(
        f"{API_PREFIX}/agents/{plan_id}/execute"
    )

    assert duplicate_response.status_code == 400
    assert "Duplicate execution is not allowed" in (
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

    assert execution_response.status_code == 404


def test_employee_cannot_create_agent_plan(client, monkeypatch):
    generate_mock_plan(monkeypatch)

    client.current_test_user["value"] = SimpleNamespace(
        full_name="Test Employee",
        role=UserRole.EMPLOYEE
    )

    response = create_plan(client)

    assert response.status_code == 403


def test_analyst_cannot_approve_agent_plan(client, monkeypatch):
    generate_mock_plan(monkeypatch)

    create_response = create_plan(client)
    assert create_response.status_code == 201

    plan_id = create_response.json()["plan"]["plan_id"]

    client.current_test_user["value"] = SimpleNamespace(
        full_name="Test Analyst",
        role=UserRole.ANALYST
    )

    response = client.post(
        f"{API_PREFIX}/agents/{plan_id}/approve"
    )

    assert response.status_code == 403
