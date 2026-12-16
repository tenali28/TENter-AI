
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.authentication.roles import UserRole
from backend.core.exceptions import TENterAIException
from backend.database.models.user import User


def get_locked_active_admins(db: Session):
    return db.scalars(
        select(User)
        .where(
            User.role == UserRole.ADMIN,
            User.is_active.is_(True)
        )
        .order_by(User.id)
        .with_for_update()
    ).all()


def get_user_or_raise(db: Session, user_id: uuid.UUID) -> User:
    user = db.scalar(
        select(User)
        .where(User.id == user_id)
        .with_for_update()
    )

    if user is None:
        raise TENterAIException(
            status_code=404,
            error="USER_NOT_FOUND",
            message="The requested user was not found."
        )

    return user


def update_user_role(
    db: Session,
    user_id: uuid.UUID,
    new_role: UserRole,
    current_admin_id: uuid.UUID
) -> User:

    try:
        active_admins = get_locked_active_admins(db)
        user = get_user_or_raise(db, user_id)

        if user.id == current_admin_id and new_role != UserRole.ADMIN:
            raise TENterAIException(
                status_code=400,
                error="SELF_ROLE_CHANGE_NOT_ALLOWED",
                message="An administrator cannot remove their own ADMIN role."
            )

        removing_active_admin = (
            user.role == UserRole.ADMIN
            and user.is_active
            and new_role != UserRole.ADMIN
        )

        if removing_active_admin and len(active_admins) <= 1:
            raise TENterAIException(
                status_code=409,
                error="LAST_ADMIN_PROTECTED",
                message="The last active administrator cannot be demoted."
            )

        user.role = new_role

        db.commit()
        db.refresh(user)

        return user

    except Exception:
        db.rollback()
        raise


def update_user_status(
    db: Session,
    user_id: uuid.UUID,
    is_active: bool,
    current_admin_id: uuid.UUID
) -> User:

    try:
        active_admins = get_locked_active_admins(db)
        user = get_user_or_raise(db, user_id)

        if user.id == current_admin_id and not is_active:
            raise TENterAIException(
                status_code=400,
                error="SELF_DEACTIVATION_NOT_ALLOWED",
                message="An administrator cannot deactivate their own account."
            )

        removing_active_admin = (
            user.role == UserRole.ADMIN
            and user.is_active
            and not is_active
        )

        if removing_active_admin and len(active_admins) <= 1:
            raise TENterAIException(
                status_code=409,
                error="LAST_ADMIN_PROTECTED",
                message="The last active administrator cannot be deactivated."
            )

        user.is_active = is_active

        db.commit()
        db.refresh(user)

        return user

    except Exception:
        db.rollback()
        raise
