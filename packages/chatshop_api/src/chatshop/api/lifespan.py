from __future__ import annotations
from contextlib import asynccontextmanager
from fastapi import FastAPI
from chatshop.config.settings import get_settings
from chatshop.db.config import build_engine, get_sessionmaker
from chatshop.db.models import Base

@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    db_url = settings.db_url or "sqlite+aiosqlite:///./chatshop_dev.db"
    engine = build_engine(db_url, echo=(settings.app_env.lower() == "local"))
    # Ensure database tables exist on startup (idempotent for SQLite and others)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    sessionmaker = get_sessionmaker(engine)
    app.state.engine = engine
    app.state.sessionmaker = sessionmaker
    try:
        yield
    finally:
        await engine.dispose()
