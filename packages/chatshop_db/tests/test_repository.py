import asyncio
from pathlib import Path

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from chatshop.db.config import build_engine, get_sessionmaker
from chatshop.db.models import Base, ChatMessage, Conversation
from chatshop.db.repositories.chat_repository import ChatRepository
from chatshop.core.chat.schemas import MessageDTO


def test_create_conversation_and_save_message(tmp_path: Path):
    async def run():
        db_url = f"sqlite+aiosqlite:///{tmp_path / 'test.db'}"
        engine = build_engine(db_url, echo=False)

        # Create tables
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

        Session = get_sessionmaker(engine)
        repo = ChatRepository(Session)

        # Create conversation
        cid = await repo.create_conversation()
        assert isinstance(cid, str) and cid

        # Save a user message
        await repo.save_message(cid, MessageDTO(role="user", content="hello"))

        # Verify persistence
        async with Session() as session:
            res_conv = await session.execute(select(Conversation).where(Conversation.id == cid))
            conv = res_conv.scalar_one()
            assert conv.id == cid

            res_msgs = await session.execute(select(ChatMessage).where(ChatMessage.conversation_id == cid))
            msgs = res_msgs.scalars().all()
            assert len(msgs) == 1
            assert msgs[0].role == "user"
            assert msgs[0].content == "hello"
            assert msgs[0].created_at is not None

        await engine.dispose()

    asyncio.run(run())


def test_foreign_key_enforced(tmp_path: Path):
    async def run():
        db_url = f"sqlite+aiosqlite:///{tmp_path / 'fk.db'}"
        engine = build_engine(db_url, echo=False)

        # Create tables
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

        Session = get_sessionmaker(engine)
        repo = ChatRepository(Session)

        # Attempt to save a message to a non-existent conversation should fail
        with pytest.raises(IntegrityError):
            await repo.save_message("does-not-exist", MessageDTO(role="user", content="orphan"))

        await engine.dispose()

    asyncio.run(run())