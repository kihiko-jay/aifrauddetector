"""Database session management (async)."""

from collections.abc import AsyncGenerator
from typing import AsyncGenerator as AG

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import NullPool

from app.config import get_settings
from app.models.base import Base

settings = get_settings()

engine = create_async_engine(
    settings.database_url,
    echo=settings.debug,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
)

# For tests, use NullPool to avoid connection issues
_test_engine = None


def get_engine(use_null_pool: bool = False):
    """Return engine (optional NullPool for tests)."""
    global _test_engine
    if use_null_pool and _test_engine is None:
        _test_engine = create_async_engine(
            settings.database_url,
            echo=False,
            poolclass=NullPool,
        )
        return _test_engine
    return engine


async_session_factory = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


async def get_async_session() -> AsyncGenerator[AsyncSession, None]:
    """Yield async session for dependency injection."""
    async with async_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


AsyncSessionLocal = async_session_factory


async def init_async_db() -> None:
    """Create tables (use Alembic in production)."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
