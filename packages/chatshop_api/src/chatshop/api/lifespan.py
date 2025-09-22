from __future__ import annotations
from contextlib import asynccontextmanager
from hashlib import sha256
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

    # Seed in-memory demo data for the Shopping assignment (no external DB needed)
    # Users (local-only, hashed passwords)
    demo_users = {
        "user": {
            "password_hash": sha256("userpass".encode("utf-8")).hexdigest(),
            "role": "user",
        },
        "admin": {
            "password_hash": sha256("adminpass".encode("utf-8")).hexdigest(),
            "role": "admin",
        },
    }
    # Sessions: session_id -> {"username": str, "role": "user"|"admin"}
    sessions = {}
    # Categories
    categories = {
        "boots": {"id": "boots", "name": "Boots"},
        "coats": {"id": "coats", "name": "Coats"},
        "jackets": {"id": "jackets", "name": "Jackets"},
        "caps": {"id": "caps", "name": "Caps"},
    }
    # Products (prices in Rs.)
    products = {
        "p1": {"id": "p1", "name": "Trail Boots", "category_id": "boots", "price": 2000},
        "p2": {"id": "p2", "name": "City Boots", "category_id": "boots", "price": 2500},
        "p3": {"id": "p3", "name": "Rain Coat", "category_id": "coats", "price": 1800},
        "p4": {"id": "p4", "name": "Winter Jacket", "category_id": "jackets", "price": 3200},
        "p5": {"id": "p5", "name": "Baseball Cap", "category_id": "caps", "price": 500},
    }
    # Carts: session_id -> {product_id -> quantity}
    carts = {}

    # Attach to app.state
    app.state.demo_users = demo_users
    app.state.sessions = sessions
    app.state.categories = categories
    app.state.products = products
    app.state.carts = carts

    try:
        yield
    finally:
        await engine.dispose()
