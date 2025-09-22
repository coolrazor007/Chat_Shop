import asyncio

from chatshop.integration.llm.client import LLMClient
from chatshop.core.chat.schemas import MessageDTO


async def fake_call_openai(prompt: str, stream: bool = False, messages=None, **kwargs):
    # Async generator that yields in chunks
    yield "Hello "
    yield "<think>noise</think>"
    yield " world"

def dummy_strip(s: str) -> str:
    return s.replace("<think>", "").replace("</think>", "").strip()


def test_openai_path_with_stripping():
    async def run():
        client = LLMClient(
            provider="openai",
            strip_thinking=True,
            call_openai_fn=fake_call_openai,
            strip_fn=dummy_strip,
        )
        msg = MessageDTO(role="user", content="Say hi")
        resp = await client.generate([msg])
        assert resp.role == "assistant"
        assert "think" not in resp.content.lower()
        assert "Hello" in resp.content
        assert "world" in resp.content
    asyncio.run(run())


def fake_call_ollama(prompt: str, stream: bool = False, **kwargs) -> str:
    return "Hi from ollama"

def test_ollama_path_no_stripping():
    async def run():
        client = LLMClient(
            provider="ollama",
            strip_thinking=False,
            call_ollama_fn=fake_call_ollama,
        )
        msg = MessageDTO(role="user", content="Ping")
        resp = await client.generate([msg])
        assert resp.role == "assistant"
        assert resp.content == "Hi from ollama"
    asyncio.run(run())
