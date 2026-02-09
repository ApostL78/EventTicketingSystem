from typing import Any

from pydantic import PostgresDsn, ValidationInfo, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "EventTicketingSystem"
    VERSION: str = "1.0.0"
    PROJECT_DESCRIPTION: str = """
    EventTicketingSystem API

    Core inventory and reservation engine for high-demand events.

    ## Features
    - **Inventory Management**: Track seat availability in real-time.
    - **Reservations**: Atomic reservation with expiration.
    - **Idempotency**: Safe retries for booking operations.
    """
    API_V1_STR: str = "/api/v1"

    # DATABASE
    POSTGRES_SERVER: str
    POSTGRES_USER: str
    POSTGRES_PASSWORD: str
    POSTGRES_DB: str
    DB_PORT: int = 5432
    SQLALCHEMY_DATABASE_URI: PostgresDsn | None = None

    @field_validator("SQLALCHEMY_DATABASE_URI", mode="before")
    @classmethod
    def assemble_db_connection(cls, v: str | None, info: ValidationInfo) -> Any:
        if isinstance(v, str):
            return v

        return PostgresDsn.build(
            scheme="postgresql+asyncpg",
            username=info.data.get("POSTGRES_USER"),
            password=info.data.get("POSTGRES_PASSWORD"),
            host=info.data.get("POSTGRES_SERVER"),
            port=info.data.get("DB_PORT"),
            path=info.data.get("POSTGRES_DB"),
        )

    # MESSAGING
    RABBITMQ_HOST: str
    RABBITMQ_PORT: int = 5672
    RABBITMQ_USER: str
    RABBITMQ_PASSWORD: str
    RABBITMQ_URL: str | None = None

    @field_validator("RABBITMQ_URL", mode="before")
    @classmethod
    def assemble_rabbitmq_connection(cls, v: str | None, info: ValidationInfo) -> Any:
        if isinstance(v, str):
            return v

        host = info.data.get("RABBITMQ_HOST")
        port = info.data.get("RABBITMQ_PORT")
        user = info.data.get("RABBITMQ_USER")
        password = info.data.get("RABBITMQ_PASSWORD")

        if host and port and user and password:
            return f"amqp://{user}:{password}@{host}:{port}/"

        return None

    RESERVATION_EXPIRY_MINUTES: int = 15

    # SECURITY
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # ADMIN
    ADMIN_USERNAME: str = "admin"
    ADMIN_PASSWORD: str

    DEBUG: bool = False

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )


settings = Settings()
