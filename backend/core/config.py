from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "TENter AI"
    APP_VERSION: str = "0.1.0"
    APP_DESCRIPTION: str = (
        "Enterprise Intelligence, Predictive Analytics "
        "and Autonomous AI Platform"
    )

    ENVIRONMENT: str = "development"
    DEBUG: bool = False
    API_PREFIX: str = "/api/v1"

    CORS_ORIGINS: str = (
        "http://localhost:5173,http://127.0.0.1:5173"
    )

    # Hosted PostgreSQL connection (Neon).
    DATABASE_URL: str | None = None

    # Cloudflare Workers AI configuration.
    CLOUDFLARE_ACCOUNT_ID: str | None = None
    CLOUDFLARE_API_TOKEN: str | None = None
    CLOUDFLARE_AI_MODEL: str = (
        "@cf/meta/llama-3.1-8b-instruct"
    )

    DB_HOST: str = "localhost"
    DB_PORT: int = 5432
    DB_NAME: str = "tenter_ai"
    DB_USER: str = "postgres"
    DB_PASSWORD: str = ""

    JWT_SECRET_KEY: str = ""
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    DOCUMENT_STORAGE_DIR: str = "storage/documents"
    MAX_DOCUMENT_SIZE_MB: int = 10

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @model_validator(mode="after")
    def validate_production_security(self) -> "Settings":
        if self.ENVIRONMENT.strip().lower() != "production":
            return self

        secret = self.JWT_SECRET_KEY.strip()
        placeholder_prefixes = ("replace_", "your_", "changeme")

        if (
            len(secret.encode("utf-8")) < 32
            or secret.lower().startswith(placeholder_prefixes)
        ):
            raise ValueError(
                "Production requires a JWT_SECRET_KEY containing "
                "at least 32 bytes of non-placeholder secret material."
            )

        if self.DEBUG:
            raise ValueError(
                "DEBUG must be false when ENVIRONMENT is production."
            )

        return self


settings = Settings()
