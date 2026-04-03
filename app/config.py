"""
Application configuration using Pydantic BaseSettings.
All settings are loaded from environment variables / .env file.
"""

from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # ── Application ──────────────────────────────────────────────────────────
    APP_NAME: str = "IRCTC Reminder System"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"

    # ── Database ─────────────────────────────────────────────────────────────
    DATABASE_URL: str = "postgresql+asyncpg://user:password@localhost:5432/irctc_reminders"
    DATABASE_POOL_SIZE: int = 10
    DATABASE_MAX_OVERFLOW: int = 20

    # ── Email (SMTP) ──────────────────────────────────────────────────────────
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USERNAME: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_USE_TLS: bool = True
    EMAIL_FROM: str = "noreply@irctcreminder.com"
    EMAIL_FROM_NAME: str = "IRCTC Reminder"

    # ── Scheduler ─────────────────────────────────────────────────────────────
    SCHEDULER_TIMEZONE: str = "Asia/Kolkata"
    # Booking opens 60 days before journey at 08:00 AM IST
    BOOKING_OPEN_DAYS_BEFORE: int = 60
    BOOKING_OPEN_HOUR: int = 8
    BOOKING_OPEN_MINUTE: int = 0

    # Reminder offsets (hours before booking opens)
    REMINDER_OFFSETS_HOURS: list[int] = [48, 24, 12]

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
    )


@lru_cache()
def get_settings() -> Settings:
    """Return cached settings singleton."""
    return Settings()
