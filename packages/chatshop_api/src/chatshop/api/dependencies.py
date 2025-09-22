from __future__ import annotations
from typing import AsyncGenerator
from fastapi import Depends, Request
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
