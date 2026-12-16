
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.api.schemas.user import UserCreate
from backend.authentication.security import (
    hash_password,
    verify_password
)
from backend.authentication.tokens import create_access_token
from backend.core.exceptions import TENterAIException
from backend.database.models.user import User


def register_user(
    db: Session,
    user_data: UserCreate
) -> User:

    normalized_email = str(user_data.email).lower()

    existing_user = db.scalar(
        select(User).where(
            User.email == normalized_email
        )
    )

    if existing_user:
        raise TENterAIException(
            status_code=409,
            error="EMAIL_ALREADY_REGISTERED",
            message="An account with this email already exists."
        )

    user = User(
        email=normalized_email,
        full_name=user_data.full_name.strip(),
        hashed_password=hash_password(user_data.password)
    )

    try:
        db.add(user)
        db.commit()
        db.refresh(user)

    except IntegrityError:
        db.rollback()

        raise TENterAIException(
            status_code=409,
            error="EMAIL_ALREADY_REGISTERED",
            message="An account with this email already exists."
        )

    return user


def authenticate_user(
    db: Session,
    email: str,
    password: str
) -> str | None:

    normalized_email = email.lower()

    user = db.scalar(
        select(User).where(
            User.email == normalized_email
        )
    )

    if user is None:
        return None

    if not user.is_active:
        return None

    if not verify_password(
        password,
        user.hashed_password
    ):
        return None

    return create_access_token(
        subject=str(user.id),
        token_version=user.token_version
    )


def change_user_password(
    db: Session,
    user: User,
    current_password: str,
    new_password: str
) -> None:

    if not verify_password(
        current_password,
        user.hashed_password
    ):
        raise TENterAIException(
            status_code=400,
            error="INCORRECT_CURRENT_PASSWORD",
            message="The current password is incorrect."
        )

    if verify_password(
        new_password,
        user.hashed_password
    ):
        raise TENterAIException(
            status_code=400,
            error="PASSWORD_UNCHANGED",
            message="The new password must be different from the current password."
        )

    try:
        user.hashed_password = hash_password(new_password)
        user.token_version += 1

        db.commit()
        db.refresh(user)

    except Exception:
        db.rollback()
        raise
