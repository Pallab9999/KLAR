"""Application settings loaded from environment variables via pydantic-settings."""

from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Klar application configuration."""

    # ── Core ──────────────────────────────────────────────────────────────
    ENVIRONMENT: str = "development"
    DEBUG: bool = True

    # ── Database ──────────────────────────────────────────────────────────
    DATABASE_URL: str = "postgresql+asyncpg://klar:klar@localhost:5432/klar"
    DATABASE_URL_SYNC: str = "postgresql://klar:klar@localhost:5432/klar"

    # ── Redis ─────────────────────────────────────────────────────────────
    REDIS_URL: str = "redis://localhost:6379/0"

    # ── Auth — Stytch ─────────────────────────────────────────────────────
    STYTCH_PROJECT_ID: str = ""
    STYTCH_SECRET: str = ""
    STYTCH_ENV: str = "test"

    # ── AI Services ───────────────────────────────────────────────────────
    ANTHROPIC_API_KEY: str = ""
    OPENAI_API_KEY: str = ""
    ELEVENLABS_API_KEY: str = ""
    RESEND_API_KEY: str = ""
    
    # ── Observability ─────────────────────────────────────────────────────
    SENTRY_DSN: str = ""

    # ── Supabase ──────────────────────────────────────────────────────────
    SUPABASE_URL: str = ""
    SUPABASE_SERVICE_KEY: str = ""

    # ── Security ──────────────────────────────────────────────────────────
    ENCRYPTION_KEY: str = ""
    CORS_ORIGINS: List[str] = ["http://localhost:3000"]

    # ── OAuth App Credentials ─────────────────────────────────────────────
    SLACK_CLIENT_ID: str = ""
    SLACK_CLIENT_SECRET: str = ""
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""
    JIRA_CLIENT_ID: str = ""
    JIRA_CLIENT_SECRET: str = ""

    # ── Cost estimation defaults ──────────────────────────────────────────
    DEFAULT_DAILY_RATE_EUR: float = 350.0
    WORKING_DAYS_PER_YEAR: int = 250

    # ── Analysis thresholds ───────────────────────────────────────────────
    MIN_SIGNALS_FOR_ANALYSIS: int = 50
    ANALYSIS_COOLDOWN_DAYS: int = 7

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
