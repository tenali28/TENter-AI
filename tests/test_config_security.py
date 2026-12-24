import secrets

import pytest
from pydantic import ValidationError

from backend.core.config import Settings


def test_development_settings_do_not_require_production_secrets():
    settings = Settings(
        ENVIRONMENT="development",
        DEBUG=True,
        JWT_SECRET_KEY="",
    )

    assert settings.ENVIRONMENT == "development"


def test_production_rejects_missing_jwt_secret():
    with pytest.raises(ValidationError, match="JWT_SECRET_KEY"):
        Settings(
            ENVIRONMENT="production",
            DEBUG=False,
            JWT_SECRET_KEY="",
        )


def test_production_rejects_short_jwt_secret():
    with pytest.raises(ValidationError, match="at least 32 bytes"):
        Settings(
            ENVIRONMENT="production",
            DEBUG=False,
            JWT_SECRET_KEY="short-secret",
        )


def test_production_rejects_placeholder_jwt_secret():
    with pytest.raises(ValidationError, match="non-placeholder"):
        Settings(
            ENVIRONMENT="production",
            DEBUG=False,
            JWT_SECRET_KEY="replace_this_with_a_real_random_secret_value",
        )


def test_production_rejects_debug_mode():
    with pytest.raises(ValidationError, match="DEBUG must be false"):
        Settings(
            ENVIRONMENT="production",
            DEBUG=True,
            JWT_SECRET_KEY=secrets.token_urlsafe(48),
        )


def test_production_accepts_valid_secret_and_debug_disabled():
    settings = Settings(
        ENVIRONMENT="production",
        DEBUG=False,
        JWT_SECRET_KEY=secrets.token_urlsafe(48),
    )

    assert settings.DEBUG is False
