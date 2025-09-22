import asyncio
from datetime import datetime
from typing import List, Dict

from chatshop.core.chat.service import ChatService
from chatshop.core.chat.schemas import MessageDTO, ChatRequestDTO


class FakeRepo:
    def __init__(self) -> None:
        self.created: List[str] = []
        self.messages: Dict[str, List[MessageDTO]] = {}
        self._counter = 0

    async def create_conversation(self) -> str:
        self._counter += 1
        cid = f"conv_{self._counter}"
        self.created.append(cid)
        self.messages[cid] = []
        return cid

    async def save_message(self, conversation_id: str, message: MessageDTO) -> None:
        if conversation_id not in self.messages:
            self.messages[conversation_id] = []
        self.messages[conversation_id].append(message)


class FakeLLM:
    def __init__(self, response_role: str = "assistant", response_text: str = "Hello!") -> None:
        self.response_role = response_role
        self.response_text = response_text
        self.calls: List[List[MessageDTO]] = []

    async def generate(self, messages: List[MessageDTO]) -> MessageDTO:
        self.calls.append(messages)
        return MessageDTO(role=self.response_role, content=self.response_text, created_at=datetime.utcnow())


def test_chat_creates_conversation_and_persists_messages():
    async def run():
        repo = FakeRepo()
        llm = FakeLLM(response_role="assistant", response_text="Hi there")
        svc = ChatService(llm=llm, repo=repo)

        req = ChatRequestDTO(
            conversation_id=None,
            messages=[MessageDTO(role="user", content="Ping?")]
        )

        resp = await svc.chat(req)

        # Conversation should have been created
        assert resp.conversation_id is not None
        assert resp.conversation_id in repo.messages

        # User message then assistant message should be saved
        saved = repo.messages[resp.conversation_id]
        assert len(saved) == 2
        assert saved[0].role == "user"
        assert saved[0].content == "Ping?"
        assert saved[1].role == "assistant"
        assert saved[1].content == "Hi there"

        # Response mirrors the assistant message
        assert resp.message.role == "assistant"
        assert resp.message.content == "Hi there"

        # LLM should have been called once with the same messages list
        assert len(llm.calls) == 1
        assert len(llm.calls[0]) == 1
        assert llm.calls[0][0].content == "Ping?"

    asyncio.run(run())


def test_chat_enforces_assistant_role_on_llm_output():
    async def run():
        repo = FakeRepo()
        # Misbehaving LLM returns role="user"
        llm = FakeLLM(response_role="user", response_text="Oops wrong role")
        svc = ChatService(llm=llm, repo=repo)

        req = ChatRequestDTO(
            conversation_id=None,
            messages=[MessageDTO(role="user", content="Say hello")]
        )

        resp = await svc.chat(req)

        # The service should coerce role to "assistant"
        assert resp.message.role == "assistant"
        assert resp.message.content == "Oops wrong role"

        # Persisted last message should also be assistant
        last = repo.messages[resp.conversation_id][-1]
        assert last.role == "assistant"
        assert last.content == "Oops wrong role"

    asyncio.run(run())