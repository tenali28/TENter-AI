from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.authentication.permissions import require_roles
from backend.authentication.roles import UserRole
from backend.database.models.user import User
from backend.database.session import get_db
from backend.services import agent_service


router = APIRouter(prefix="/agents", tags=["AI Agent Workflow"])


class AgentPlanRequest(BaseModel):
    request: str = Field(min_length=5, max_length=4000)


def _raise_agent_service_error(error: Exception) -> None:
    if isinstance(error, agent_service.AgentPlanNotFoundError):
        raise HTTPException(status_code=404, detail=str(error)) from error
    if isinstance(error, (agent_service.AgentPlanConflictError, agent_service.AgentPlanValidationError)):
        raise HTTPException(status_code=400, detail=str(error)) from error
    if isinstance(error, RuntimeError):
        raise HTTPException(status_code=503, detail=str(error)) from error
    raise HTTPException(
        status_code=500,
        detail="Could not process the agent workflow request.",
    ) from error


@router.post("/plans", status_code=status.HTTP_201_CREATED)
def create_agent_plan(
    payload: AgentPlanRequest,
    current_user: User = Depends(require_roles(UserRole.ADMIN, UserRole.ANALYST)),
    db: Session = Depends(get_db),
):
    try:
        return agent_service.create_agent_plan(payload.request, current_user, db)
    except Exception as error:
        _raise_agent_service_error(error)


@router.get("/pending")
def get_pending_agent_plans(
    current_user: User = Depends(require_roles(UserRole.ADMIN, UserRole.ANALYST)),
    db: Session = Depends(get_db),
):
    return agent_service.list_pending_agent_plans(db)


@router.post("/{plan_id}/approve")
def approve_agent_plan(
    plan_id: UUID,
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    try:
        return agent_service.decide_agent_plan(plan_id, "approve", current_user, db)
    except Exception as error:
        _raise_agent_service_error(error)


@router.post("/{plan_id}/reject")
def reject_agent_plan(
    plan_id: UUID,
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    try:
        return agent_service.decide_agent_plan(plan_id, "reject", current_user, db)
    except Exception as error:
        _raise_agent_service_error(error)


@router.post("/{plan_id}/execute")
def execute_agent_plan(
    plan_id: UUID,
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    try:
        return agent_service.execute_agent_plan(plan_id, db)
    except Exception as error:
        _raise_agent_service_error(error)
