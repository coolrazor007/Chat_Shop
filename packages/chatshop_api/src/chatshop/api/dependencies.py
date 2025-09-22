from __future__ import annotations
from typing import AsyncGenerator, Any, Dict
from fastapi import Depends, Request, Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from chatshop.config.settings import get_settings as _load_settings
from chatshop.core.chat.service import ChatService
from chatshop.integration.llm.client import LLMClient
from chatshop.db.repositories.chat_repository import ChatRepository

def get_settings():
    return _load_settings()

async def get_db(request: Request) -> AsyncGenerator[AsyncSession, None]:
    Session = request.app.state.sessionmaker
    async with Session() as session:  # type: ignore[func-returns-value]
        yield session

def get_chat_service(request: Request) -> ChatService:
    # Wire default LLM and repository; tests can override this dependency
    llm = LLMClient(provider="openai", strip_thinking=True)
    repo = ChatRepository(request.app.state.sessionmaker)
    return ChatService(llm=llm, repo=repo)

def get_session(request: Request, x_session_id: str | None = Header(default=None, alias="X-Session-Id")) -> Dict[str, Any]:
    sessions = getattr(request.app.state, "sessions", None) or {}
    if not x_session_id or x_session_id not in sessions:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing or invalid session")
    stored = sessions[x_session_id]
    # Return a copy with the session_id included (avoid mutating the stored record)
    return {"session_id": x_session_id, **stored}

def require_user_session(session: Dict[str, Any] = Depends(get_session)) -> Dict[str, Any]:
    if session.get("role") != "user":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admins are not allowed to perform user-only actions",
        )
    return session

def require_admin_session(session: Dict[str, Any] = Depends(get_session)) -> Dict[str, Any]:
    if session.get("role") != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Users are not allowed to perform admin-only actions",
        )
    return session
