"""SQLAlchemy 2 async engine and session factory.

The engine is created once from `settings.DATABASE_URL`.  Both SQLite
(development) and PostgreSQL (production) are supported — the dialect
is determined by the URL scheme:

  sqlite+aiosqlite://...   → aiosqlite driver
  postgresql+asyncpg://... → asyncpg driver

Usage::

    async with get_session() as session:
        result = await session.execute(select(Model))
"""
from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from ..config import get_settings

_settings = get_settings()

# SQLite needs check_same_thread=False surfaced via connect_args
_connect_args: dict = {}
if _settings.DATABASE_URL.startswith("sqlite"):
    _connect_args = {"check_same_thread": False}

engine = create_async_engine(
    _settings.DATABASE_URL,
    connect_args=_connect_args,
    echo=False,          # set True to log all SQL in dev
    pool_pre_ping=True,
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
    autocommit=False,
)


@asynccontextmanager
async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """Yield a database session and handle commit/rollback."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def create_all_tables() -> None:
    """Create all ORM-mapped tables (idempotent — uses CREATE IF NOT EXISTS).

    Called once at application startup when no Alembic migration is running.
    In production, prefer `alembic upgrade head` instead.
    """
    from .models import Base  # local import to avoid circular
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
