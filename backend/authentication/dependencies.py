
import uuid

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.authentication.tokens import decode_access_token
from backend.database.models.user import User
from backend.database.session import get_db


bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db)
) -> User:

    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate authentication credentials.",
        headers={"WWW-Authenticate": "Bearer"}
    )

    if credentials is None:
        raise credentials_exception

    try:
        payload = decode_access_token(credentials.credentials)

        user_id = payload.get("sub")
        token_version = payload.get("ver")

        if not user_id or not isinstance(token_version, int):
            raise credentials_exception

        parsed_user_id = uuid.UUID(user_id)

    except (
        jwt.InvalidTokenError,
        ValueError,
        TypeError
    ):
        raise credentials_exception

    user = db.scalar(
        select(User).where(
            User.id == parsed_user_id
        )
    )

    if (
        user is None
        or not user.is_active
        or token_version != user.token_version
    ):
        raise credentials_exception

    return user
