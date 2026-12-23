
from datetime import datetime, timezone
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ai_engine.agents.agent_planner import generate_plan
from ai_engine.agents.execution_manager import (
    simulate_itsm_action,
    validate_actions,
)

from backend.authentication.permissions import require_roles
from backend.authentication.roles import UserRole
from backend.database.models.agent_plan import AgentPlan
from backend.database.models.user import User
from backend.database.session import get_db


router = APIRouter(
    prefix="/agents",
    tags=["AI Agent Workflow"],
)


class AgentPlanRequest(BaseModel):
    request: str = Field(
        min_length=5,
        max_length=4000,
    )


def get_plan_or_404(db: Session, plan_id: uuid.UUID):
    statement = (
        select(AgentPlan)
        .where(AgentPlan.id == plan_id)
        .with_for_update()
    )

    plan_record = db.execute(statement).scalar_one_or_none()

    if plan_record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No action plan found with ID: {plan_id}",
        )

    return plan_record


@router.post(
    "/plans",
    status_code=status.HTTP_201_CREATED,
)
def create_agent_plan(
    payload: AgentPlanRequest,
    current_user: User = Depends(
        require_roles(UserRole.ADMIN, UserRole.ANALYST)
    ),
    db: Session = Depends(get_db),
):
    try:
        plan = generate_plan(payload.request)

        plan_id = uuid.UUID(plan["plan_id"])

        plan_record = AgentPlan(
            id=plan_id,
            created_by_id=current_user.id,
            plan_data=plan,
            status="PENDING_APPROVAL",
        )

        db.add(plan_record)
        db.commit()
        db.refresh(plan_record)

        return {
            "message": "Action plan generated successfully.",
            "plan": plan_record.plan_data,
            "storage": "Neon PostgreSQL",
        }

    except RuntimeError as error:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(error),
        )

    except Exception:
        db.rollback()
        raise


@router.get("/pending")
def get_pending_agent_plans(
    current_user: User = Depends(
        require_roles(UserRole.ADMIN, UserRole.ANALYST)
    ),
    db: Session = Depends(get_db),
):
    statement = (
        select(AgentPlan)
        .where(AgentPlan.status == "PENDING_APPROVAL")
        .order_by(AgentPlan.created_at.desc())
    )

    records = db.execute(statement).scalars().all()

    return {
        "count": len(records),
        "plans": [
            record.plan_data
            for record in records
        ],
    }


def decide_agent_plan(
    plan_id: uuid.UUID,
    decision: str,
    current_user: User,
    db: Session,
):
    plan_record = get_plan_or_404(db, plan_id)

    if plan_record.status != "PENDING_APPROVAL":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Plan is not awaiting approval.",
        )

    if decision not in ("approve", "reject"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Decision must be approve or reject.",
        )

    now = datetime.now(timezone.utc)

    updated_plan = dict(plan_record.plan_data)

    updated_plan["reviewed_by"] = current_user.full_name
    updated_plan["reviewed_at"] = now.isoformat()

    if decision == "approve":
        new_status = "APPROVED"
        message = "Action plan approved successfully."
    else:
        new_status = "REJECTED"
        message = "Action plan rejected successfully."

    updated_plan["status"] = new_status

    plan_record.plan_data = updated_plan
    plan_record.status = new_status
    plan_record.reviewed_by_id = current_user.id
    plan_record.reviewed_at = now

    db.commit()
    db.refresh(plan_record)

    return {
        "message": message,
        "plan": plan_record.plan_data,
        "reviewer": current_user.full_name,
        "storage": "Neon PostgreSQL",
        "execution_performed": False,
    }


@router.post("/{plan_id}/approve")
def approve_agent_plan(
    plan_id: uuid.UUID,
    current_user: User = Depends(
        require_roles(UserRole.ADMIN)
    ),
    db: Session = Depends(get_db),
):
    try:
        return decide_agent_plan(
            plan_id=plan_id,
            decision="approve",
            current_user=current_user,
            db=db,
        )

    except HTTPException:
        db.rollback()
        raise

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not process the approval decision.",
        )


@router.post("/{plan_id}/reject")
def reject_agent_plan(
    plan_id: uuid.UUID,
    current_user: User = Depends(
        require_roles(UserRole.ADMIN)
    ),
    db: Session = Depends(get_db),
):
    try:
        return decide_agent_plan(
            plan_id=plan_id,
            decision="reject",
            current_user=current_user,
            db=db,
        )

    except HTTPException:
        db.rollback()
        raise

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not process the rejection decision.",
        )


@router.post("/{plan_id}/execute")
def execute_agent_plan(
    plan_id: uuid.UUID,
    current_user: User = Depends(
        require_roles(UserRole.ADMIN)
    ),
    db: Session = Depends(get_db),
):
    try:
        plan_record = get_plan_or_404(db, plan_id)

        if plan_record.status != "APPROVED":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only approved plans can be executed.",
            )

        plan = plan_record.plan_data

        if not isinstance(plan, dict):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid action plan format.",
            )

        if plan.get("plan_id") != str(plan_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Plan ID does not match the requested ID.",
            )

        if plan.get("status") != "APPROVED":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Plan approval status is invalid.",
            )

        actions = validate_actions(plan)

        action_results = [
            simulate_itsm_action(action)
            for action in actions
        ]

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

        plan_record.plan_data = updated_plan
        plan_record.status = "EXECUTED"
        plan_record.execution_result = execution_result
        plan_record.executed_at = now

        db.commit()
        db.refresh(plan_record)

        return {
            "message": "Mock execution completed.",
            "execution": plan_record.execution_result,
            "storage": "Neon PostgreSQL",
            "real_itsm_action_performed": False,
        }

    except HTTPException:
        db.rollback()
        raise

    except ValueError as error:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        )

    except Exception:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not execute the approved action plan.",
        )
