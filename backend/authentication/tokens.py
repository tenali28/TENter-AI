
from datetime import datetime, timedelta, timezone

import jwt

from backend.core.config import settings


def create_access_token(
    subject: str,
    expires_delta: timedelta | None = None,
    token_version: int = 0
) -> str:

    if not settings.JWT_SECRET_KEY:
        raise RuntimeError("JWT secret key is not configured.")

    now = datetime.now(timezone.utc)

    expire = now + (
        expires_delta
        if expires_delta is not None
        else timedelta(
            minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
        )
    )

    payload = {
        "sub": subject,
        "ver": token_version,
        "iat": now,
        "exp": expire
    }

    return jwt.encode(
        payload,
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM
    )


def decode_access_token(token: str) -> dict:

    if not settings.JWT_SECRET_KEY:
        raise RuntimeError("JWT secret key is not configured.")

    return jwt.decode(
        token,
        settings.JWT_SECRET_KEY,
        algorithms=[settings.JWT_ALGORITHM]
    )
