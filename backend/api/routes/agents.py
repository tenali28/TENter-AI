
import json
from pathlib import Path
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from ai_engine.agents.agent_planner import (
    generate_plan,
    save_plan
)
from ai_engine.agents.approval_manager import (
    PENDING_DIR,
    decide_plan
)
from ai_engine.agents.execution_manager import execute_plan

from backend.authentication.permissions import require_roles
from backend.authentication.roles import UserRole
from backend.database.models.user import User


router = APIRouter(
    prefix="/agents",
    tags=["AI Agent Workflow"]
)


class AgentPlanRequest(BaseModel):
    request: str = Field(
        min_length=5,
        max_length=4000
    )


@router.post(
    "/plans",
    status_code=status.HTTP_201_CREATED
)
def create_agent_plan(
    payload: AgentPlanRequest,
    current_user: User = Depends(
        require_roles(UserRole.ADMIN, UserRole.ANALYST)
    )
):
    try:
        plan = generate_plan(payload.request)
        file_path = save_plan(plan)

        return {
            "message": "Action plan generated successfully.",
            "plan": plan,
            "storage_path": str(file_path)
        }

    except RuntimeError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(error)
        )

    except OSError:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not save the generated action plan."
        )


@router.get("/pending")
def get_pending_agent_plans(
    current_user: User = Depends(
        require_roles(UserRole.ADMIN, UserRole.ANALYST)
    )
):
    PENDING_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    plans = []

    try:
        for file_path in PENDING_DIR.glob("*.json"):
            with file_path.open("r", encoding="utf-8") as file:
                plan = json.load(file)

            if isinstance(plan, dict):
                plans.append(plan)

    except (OSError, json.JSONDecodeError):
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not read pending action plans."
        )

    plans.sort(
        key=lambda item: item.get("created_at", ""),
        reverse=True
    )

    return {
        "count": len(plans),
        "plans": plans
    }


@router.post("/{plan_id}/approve")
def approve_agent_plan(
    plan_id: uuid.UUID,
    current_user: User = Depends(
        require_roles(UserRole.ADMIN)
    )
):
    try:
        plan, saved_path = decide_plan(
            plan_id=str(plan_id),
            decision="approve",
            reviewer=current_user.full_name
        )

        return {
            "message": "Action plan approved successfully.",
            "plan": plan,
            "reviewer": current_user.full_name,
            "storage_path": str(saved_path),
            "execution_performed": False
        }

    except FileNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error)
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error)
        )

    except (OSError, json.JSONDecodeError):
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not process the approval decision."
        )


@router.post("/{plan_id}/reject")
def reject_agent_plan(
    plan_id: uuid.UUID,
    current_user: User = Depends(
        require_roles(UserRole.ADMIN)
    )
):
    try:
        plan, saved_path = decide_plan(
            plan_id=str(plan_id),
            decision="reject",
            reviewer=current_user.full_name
        )

        return {
            "message": "Action plan rejected successfully.",
            "plan": plan,
            "reviewer": current_user.full_name,
            "storage_path": str(saved_path),
            "execution_performed": False
        }

    except FileNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error)
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error)
        )

    except (OSError, json.JSONDecodeError):
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not process the rejection decision."
        )


@router.post("/{plan_id}/execute")
def execute_agent_plan(
    plan_id: uuid.UUID,
    current_user: User = Depends(
        require_roles(UserRole.ADMIN)
    )
):
    try:
        result, result_path = execute_plan(
            str(plan_id)
        )

        return {
            "message": "Mock execution completed.",
            "execution": result,
            "storage_path": str(result_path),
            "real_itsm_action_performed": False
        }

    except FileNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error)
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error)
        )

    except (OSError, json.JSONDecodeError):
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not execute the approved action plan."
        )
