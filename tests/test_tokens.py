
from datetime import timedelta

import jwt
import pytest

from backend.authentication.tokens import (
    create_access_token,
    decode_access_token
)
from backend.core.config import settings


def test_access_token_creation():
    token = create_access_token("user-123")

    assert isinstance(token, str)
    assert len(token) > 0


def test_access_token_decoding():
    token = create_access_token("user-123")

    payload = decode_access_token(token)

    assert payload["sub"] == "user-123"
    assert "iat" in payload
    assert "exp" in payload


def test_expired_token_is_rejected():
    token = create_access_token(
        "user-123",
        expires_delta=timedelta(seconds=-1)
    )

    with pytest.raises(jwt.ExpiredSignatureError):
        decode_access_token(token)


def test_invalid_token_is_rejected():
    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token("invalid.token.value")


def test_token_uses_configured_algorithm():
    token = create_access_token("user-123")

    header = jwt.get_unverified_header(token)

    assert header["alg"] == settings.JWT_ALGORITHM
