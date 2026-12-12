from functools import lru_cache

from pydantic import EmailStr, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="EXPENSE_",
        extra="ignore",
    )

    app_name: str = "Expense Tracker API"
    environment: str = "development"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"
    database_url: str = (
        "postgresql+psycopg://expense_user:expense_password@localhost:5432/expense_tracker"
    )
    jwt_secret_key: str = Field(default="development-secret-change-me-please-123456", min_length=32)
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    otp_expire_minutes: int = 10
    otp_max_attempts: int = 5
    cors_origins: list[str] = ["http://localhost:5173"]

    email_backend: str = "console"
    email_from: EmailStr = "no-reply@example.com"
    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_username: str | None = None
    smtp_password: str | None = None
    smtp_use_tls: bool = True

    @field_validator("api_v1_prefix")
    @classmethod
    def validate_prefix(cls, value: str) -> str:
        if not value.startswith("/"):
            raise ValueError("API_V1_PREFIX must start with '/'")
        return value.rstrip("/")

    @field_validator("email_backend")
    @classmethod
    def validate_email_backend(cls, value: str) -> str:
        value = value.lower()
        if value not in {"console", "smtp"}:
            raise ValueError("EMAIL_BACKEND must be 'console' or 'smtp'")
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
