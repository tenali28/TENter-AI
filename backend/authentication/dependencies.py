
import uuid

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.authentication.tokens import decode_access_token
from backend.core.config import settings
from backend.database.models.user import User
from backend.database.session import get_db


oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl=f"{settings.API_PREFIX}/auth/login"
)


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
) -> User:

    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate authentication credentials.",
        headers={"WWW-Authenticate": "Bearer"}
    )

    try:
        payload = decode_access_token(token)

        user_id = payload.get("sub")

        if not user_id:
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

    if user is None or not user.is_active:
        raise credentials_exception

    return user
