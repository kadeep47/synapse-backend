"""
Synapse – Application Configuration
Reads all configuration from environment variables.
"""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── Application ──────────────────────────────────────────────────────────
    app_env: str = "development"
    app_debug: bool = True
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    app_title: str = "Synapse API"
    app_version: str = "0.1.0"
    app_description: str = "Real-time competitive gamified medical quiz platform"
    cors_origins: str = ""  # Comma-separated allowed origins for production

    # ── Database ─────────────────────────────────────────────────────────────
    database_url: str = "postgresql+asyncpg://synapse:synapse@localhost:5432/synapse_db"
    # Sync URL used by Alembic only
    database_url_sync: str = "postgresql://synapse:synapse@localhost:5432/synapse_db"
    db_echo: bool = False  # Set True to log all SQL in dev

    # ── Redis ────────────────────────────────────────────────────────────────
    redis_url: str = "redis://localhost:6379/0"
    arq_redis_url: str = "redis://localhost:6379/1"

    # ── Security ─────────────────────────────────────────────────────────────
    secret_key: str = "CHANGE_ME_IN_PRODUCTION"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 30

    # ── ELO ──────────────────────────────────────────────────────────────────
    default_elo_rating: int = 1000
    elo_k_factor: int = 32

    # ── Rate Limiting ─────────────────────────────────────────────────────────
    rate_limit_requests: int = 100
    rate_limit_window_seconds: int = 60

    # ── Leaderboard Redis Keys ────────────────────────────────────────────────
    leaderboard_global_key: str = "leaderboard:global"
    leaderboard_weekly_key_prefix: str = "leaderboard:weekly"
    leaderboard_topic_key_prefix: str = "leaderboard:topic"

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance (singleton)."""
    return Settings()


settings = get_settings()
