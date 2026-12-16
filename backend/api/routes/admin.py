
import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.api.schemas.user import (
    UserResponse,
    UserRoleUpdate,
    UserStatusUpdate
)
from backend.authentication.dependencies import get_current_user
from backend.authentication.permissions import require_roles
from backend.authentication.roles import UserRole
from backend.database.models.user import User
from backend.database.session import get_db
from backend.services.user_management import (
    update_user_role,
    update_user_status
)


router = APIRouter(
    prefix="/admin",
    tags=["Administration"],
    dependencies=[Depends(require_roles(UserRole.ADMIN))]
)


@router.get(
    "/users",
    response_model=list[UserResponse]
)
def list_users(
    db: Session = Depends(get_db),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0)
):
    users = db.scalars(
        select(User)
        .order_by(User.created_at.desc())
        .limit(limit)
        .offset(offset)
    ).all()

    return users


@router.patch(
    "/users/{user_id}/role",
    response_model=UserResponse
)
def change_user_role(
    user_id: uuid.UUID,
    role_data: UserRoleUpdate,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_user)
):
    return update_user_role(
        db=db,
        user_id=user_id,
        new_role=role_data.role,
        current_admin_id=current_admin.id
    )


@router.patch(
    "/users/{user_id}/status",
    response_model=UserResponse
)
def change_user_status(
    user_id: uuid.UUID,
    status_data: UserStatusUpdate,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_user)
):
    return update_user_status(
        db=db,
        user_id=user_id,
        is_active=status_data.is_active,
        current_admin_id=current_admin.id
    )
