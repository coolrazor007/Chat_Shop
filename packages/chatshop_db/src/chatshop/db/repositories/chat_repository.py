from __future__ import annotations

from datetime import datetime, timezone
from typing import Callable, Awaitable

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from chatshop.core.chat.ports import ChatRepoPort
from chatshop.core.chat.schemas import MessageDTO
from chatshop.db.models import ChatMessage, Conversation


class ChatRepository(ChatRepoPort):  # type: ignore[misc]
    def __init__(self, sessionmaker: async_sessionmaker[AsyncSession]) -> None:
        self._sessionmaker = sessionmaker

    async def create_conversation(self) -> str:
        async with self._sessionmaker() as session:
            conv = Conversation()
            session.add(conv)
            # Flush to get PK without committing yet
            await session.flush()
            cid = conv.id
            await session.commit()
            return cid

    async def save_message(self, conversation_id: str, message: MessageDTO) -> None:
        created_at = message.created_at or datetime.now(timezone.utc)
        row = ChatMessage(
            conversation_id=conversation_id,
            role=message.role,
            content=message.content,
            created_at=created_at,
        )
        async with self._sessionmaker() as session:
            session.add(row)
            await session.commit()