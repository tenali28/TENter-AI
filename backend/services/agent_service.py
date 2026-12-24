"""Business workflows for the AI agent plan lifecycle."""
import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from ai_engine.agents.agent_planner import generate_plan
from ai_engine.agents.execution_manager import simulate_itsm_action, validate_actions
from backend.database.models.agent_plan import AgentPlan
from backend.database.models.user import User


class AgentPlanNotFoundError(Exception):
    """The requested plan does not exist."""


class AgentPlanConflictError(Exception):
    """The plan is not in the required workflow state."""


class AgentPlanValidationError(Exception):
    """The stored plan or requested decision is invalid."""


def _get_plan_or_raise(db: Session, plan_id: uuid.UUID) -> AgentPlan:
    statement = select(AgentPlan).where(AgentPlan.id == plan_id).with_for_update()
    record = db.execute(statement).scalar_one_or_none()
    if record is None:
        raise AgentPlanNotFoundError(f"No action plan found with ID: {plan_id}")
    return record


def create_agent_plan(request: str, current_user: User, db: Session) -> dict:
    try:
        plan = generate_plan(request)
        record = AgentPlan(
            id=uuid.UUID(plan["plan_id"]),
            created_by_id=current_user.id,
            plan_data=plan,
            status="PENDING_APPROVAL",
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        return {
            "message": "Action plan generated successfully.",
            "plan": record.plan_data,
            "storage": "Neon PostgreSQL",
        }
    except Exception:
        db.rollback()
        raise


def list_pending_agent_plans(db: Session) -> dict:
    statement = (
        select(AgentPlan)
        .where(AgentPlan.status == "PENDING_APPROVAL")
        .order_by(AgentPlan.created_at.desc())
    )
    records = db.execute(statement).scalars().all()
    return {"count": len(records), "plans": [record.plan_data for record in records]}


def decide_agent_plan(plan_id: uuid.UUID, decision: str, current_user: User, db: Session) -> dict:
    try:
        if decision not in ("approve", "reject"):
            raise AgentPlanValidationError("Decision must be approve or reject.")
        record = _get_plan_or_raise(db, plan_id)
        if record.status != "PENDING_APPROVAL":
            raise AgentPlanConflictError("Plan is not awaiting approval.")

        now = datetime.now(timezone.utc)
        updated_plan = dict(record.plan_data)
        updated_plan["reviewed_by"] = current_user.full_name
        updated_plan["reviewed_at"] = now.isoformat()
        if decision == "approve":
            new_status = "APPROVED"
            message = "Action plan approved successfully."
        else:
            new_status = "REJECTED"
            message = "Action plan rejected successfully."

        updated_plan["status"] = new_status
        record.plan_data = updated_plan
        record.status = new_status
        record.reviewed_by_id = current_user.id
        record.reviewed_at = now
        db.commit()
        db.refresh(record)
        return {
            "message": message,
            "plan": record.plan_data,
            "reviewer": current_user.full_name,
            "storage": "Neon PostgreSQL",
            "execution_performed": False,
        }
    except Exception:
        db.rollback()
        raise


def execute_agent_plan(plan_id: uuid.UUID, db: Session) -> dict:
    try:
        record = _get_plan_or_raise(db, plan_id)
        if record.status != "APPROVED":
            raise AgentPlanConflictError("Only approved plans can be executed.")

        plan = record.plan_data
        if not isinstance(plan, dict):
            raise AgentPlanValidationError("Invalid action plan format.")
        if plan.get("plan_id") != str(plan_id):
            raise AgentPlanValidationError("Plan ID does not match the requested ID.")
        if plan.get("status") != "APPROVED":
            raise AgentPlanValidationError("Plan approval status is invalid.")

        try:
            actions = validate_actions(plan)
        except ValueError as error:
            raise AgentPlanValidationError(str(error)) from error

        action_results = [simulate_itsm_action(action) for action in actions]
        now = datetime.now(timezone.utc)
        execution_result = {
            "plan_id": str(plan_id),
            "request_summary": plan["request_summary"],
            "original_status": "APPROVED",
            "execution_status": "SIMULATED",
            "execution_mode": "MOCK",
            "executed_at": now.isoformat(),
            "reviewed_by": plan.get("reviewed_by"),
            "action_results": action_results,
            "real_itsm_action_performed": False,
        }
        updated_plan = dict(plan)
        updated_plan["status"] = "EXECUTED"
        record.plan_data = updated_plan
        record.status = "EXECUTED"
        record.execution_result = execution_result
        record.executed_at = now
        db.commit()
        db.refresh(record)
        return {
            "message": "Mock execution completed.",
            "execution": record.execution_result,
            "storage": "Neon PostgreSQL",
            "real_itsm_action_performed": False,
        }
    except Exception:
        db.rollback()
        raise
