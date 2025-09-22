from __future__ import annotations

from typing import Optional

from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine


def build_engine(db_url: str, echo: bool = False) -> AsyncEngine:
    """
    Build an AsyncEngine for SQLAlchemy.

    For SQLite, enables foreign key enforcement.
    """
    engine: AsyncEngine = create_async_engine(db_url, echo=echo, pool_pre_ping=True, future=True)

    if db_url.startswith("sqlite+aiosqlite"):
        # Enable foreign keys on SQLite
        @event.listens_for(engine.sync_engine, "connect")
        def _set_sqlite_pragma(dbapi_connection, connection_record):  # type: ignore[no-redef]
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return engine


def get_sessionmaker(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    """
    Return an async sessionmaker bound to the given engine.
    """
    return async_sessionmaker(engine, expire_on_commit=False)