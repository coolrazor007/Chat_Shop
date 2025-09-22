from __future__ import annotations

from fastapi import FastAPI

from chatshop.config.settings import get_settings
from chatshop.logging.config import configure_logging

from .lifespan import lifespan
from .middleware import install_middleware
from .routers.v1 import v1_router


def create_app() -> FastAPI:
    settings = get_settings()
    # Configure logging early
    configure_logging(level=settings.log_level, structured=False)

    app = FastAPI(
        title="ChatShop API",
        version="0.1.0",
        lifespan=lifespan,
    )

    install_middleware(app, settings)
    app.include_router(v1_router, prefix="/v1")

    return app