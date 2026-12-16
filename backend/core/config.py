
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "TENter AI"
    APP_VERSION: str = "0.1.0"
    APP_DESCRIPTION: str = (
        "Enterprise Intelligence, Predictive Analytics "
        "and Autonomous AI Platform"
    )
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    API_PREFIX: str = "/api/v1"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()
