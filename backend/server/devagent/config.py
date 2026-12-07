"""DevAgent application settings.

Loaded once at startup via `get_settings()`. All environment variables are
declared here — no raw `os.environ.get()` calls elsewhere.
"""
from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # ------------------------------------------------------------------ #
    # Feature flags
    # ------------------------------------------------------------------ #
    LEGACY_AUTH: bool = Field(
        default=True,
        description="When True, PAT form + session cookie are used. "
                    "When False, Supabase PKCE OAuth + JWT middleware are active.",
    )

    # ------------------------------------------------------------------ #
    # Session
    # ------------------------------------------------------------------ #
    SESSION_SECRET: str = Field(
        default="dev-only-change-this-session-secret-before-deployment",
        description="Starlette SessionMiddleware secret. Must be changed in production.",
    )

    # ------------------------------------------------------------------ #
    # Database
    # ------------------------------------------------------------------ #
    DATABASE_URL: str = Field(
        default="sqlite+aiosqlite:///./backend/server/devagent_memory.db",
        description="SQLAlchemy async database URL. "
                    "Use 'postgresql+asyncpg://...' in production.",
    )

    # ------------------------------------------------------------------ #
    # GitHub
    # ------------------------------------------------------------------ #
    GITHUB_API_URL: str = Field(default="https://api.github.com")

    # ------------------------------------------------------------------ #
    # Supabase (required when LEGACY_AUTH=False)
    # ------------------------------------------------------------------ #
    SUPABASE_URL: str = Field(default="")
    SUPABASE_ANON_KEY: str = Field(default="")
    SUPABASE_SERVICE_ROLE_KEY: str = Field(default="")  # never sent to frontend
    SUPABASE_JWT_SECRET: str = Field(default="")

    # ------------------------------------------------------------------ #
    # Redis / task queue
    # ------------------------------------------------------------------ #
    REDIS_URL: str = Field(
        default="",
        description="Redis connection URL for RQ. Empty → BackgroundTasks fallback.",
    )

    # ------------------------------------------------------------------ #
    # LLM / AI
    # ------------------------------------------------------------------ #
    GEMINI_API_KEY: str = Field(default="")

    # ------------------------------------------------------------------ #
    # Webhook (Phase 2)
    # ------------------------------------------------------------------ #
    GITHUB_WEBHOOK_SECRET: str = Field(default="")

    # ------------------------------------------------------------------ #
    # ChromaDB (Phase 3b)
    # ------------------------------------------------------------------ #
    CHROMA_HOST: str = Field(default="localhost")
    CHROMA_PORT: int = Field(default=8002)

    # ------------------------------------------------------------------ #
    # Embedding (Phase 3a)
    # ------------------------------------------------------------------ #
    EMBEDDING_MODEL: str = Field(default="BAAI/bge-small-en-v1.5")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
