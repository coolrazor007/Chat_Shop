from __future__ import annotations
from typing import Sequence
from fastapi import FastAPI
from starlette.middleware.cors import CORSMiddleware

def install_middleware(app: FastAPI, settings) -> None:
    origins: Sequence[str] = getattr(settings, "cors_origins", []) or []
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(origins),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
