from fastapi import APIRouter
from .health import router as health_router
from .chat import router as chat_router
from .shop import router as shop_router

v1_router = APIRouter()
v1_router.include_router(health_router)
v1_router.include_router(chat_router)
v1_router.include_router(shop_router)
