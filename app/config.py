"""Application configuration from environment variables."""

from functools import lru_cache
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # App
    app_env: str = Field(default="development", alias="APP_ENV")
    debug: bool = Field(default=False, alias="DEBUG")
    api_prefix: str = Field(default="/api/v1", alias="API_PREFIX")
    secret_key: str = Field(default="change-me-in-production", alias="SECRET_KEY")

    # Database
    database_url: str = Field(
        default="postgresql+asyncpg://postgres:postgres@localhost:5432/aifraud",
        alias="DATABASE_URL",
    )
    database_url_sync: str = Field(
        default="postgresql://postgres:postgres@localhost:5432/aifraud",
        alias="DATABASE_URL_SYNC",
    )

    # Redis
    redis_url: str = Field(default="redis://localhost:6379/0", alias="REDIS_URL")
    celery_broker_url: str = Field(
        default="redis://localhost:6379/1", alias="CELERY_BROKER_URL"
    )

    # JWT
    jwt_algorithm: str = Field(default="HS256", alias="JWT_ALGORITHM")
    jwt_expire_minutes: int = Field(default=60, alias="JWT_EXPIRE_MINUTES")
    jwt_refresh_expire_days: int = Field(default=7, alias="JWT_REFRESH_EXPIRE_DAYS")

    # Rate limiting
    rate_limit_requests: int = Field(default=100, alias="RATE_LIMIT_REQUESTS")
    rate_limit_window_seconds: int = Field(
        default=60, alias="RATE_LIMIT_WINDOW_SECONDS"
    )

    # Payment
    stripe_api_key: Optional[str] = Field(default=None, alias="STRIPE_API_KEY")
    stripe_webhook_secret: Optional[str] = Field(
        default=None, alias="STRIPE_WEBHOOK_SECRET"
    )
    paypal_client_id: Optional[str] = Field(default=None, alias="PAYPAL_CLIENT_ID")
    paypal_client_secret: Optional[str] = Field(
        default=None, alias="PAYPAL_CLIENT_SECRET"
    )

    # Fraud thresholds
    fraud_auto_approve_max: int = Field(default=30, alias="FRAUD_AUTO_APPROVE_MAX")
    fraud_manual_review_max: int = Field(default=70, alias="FRAUD_MANUAL_REVIEW_MAX")
    fraud_auto_reject_min: int = Field(default=71, alias="FRAUD_AUTO_REJECT_MIN")

    # Observability
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    metrics_enabled: bool = Field(default=True, alias="METRICS_ENABLED")

    # License (required in production when enforcing)
    license_key: Optional[str] = Field(default=None, alias="LICENSE_KEY")
    license_secret: Optional[str] = Field(default=None, alias="LICENSE_SECRET")
    license_validation_url: Optional[str] = Field(
        default=None, alias="LICENSE_VALIDATION_URL"
    )
    license_enforce: bool = Field(default=True, alias="LICENSE_ENFORCE")


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
