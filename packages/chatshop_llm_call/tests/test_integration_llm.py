import os
import socket
import asyncio
import pytest


def is_port_open(host: str, port: int, timeout: float = 1.5) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def collect_async_gen(async_gen) -> str:
    async def _collect():
        parts = []
        async for chunk in async_gen:
            if chunk:
                parts.append(chunk)
        return "".join(parts)

    # Avoid needing pytest-asyncio by driving the loop ourselves
    return asyncio.run(_collect())


@pytest.mark.integration_llm
def test_openai_nonstreaming_returns_text():
    # Import inside the test to allow skipping if dependency/env is missing
    query = pytest.importorskip("chatshop.llm_call.query")

    host = os.getenv("OLLAMA_HOST", "localhost")
    port = int(os.getenv("OLLAMA_PORT", "11434"))

    if not is_port_open(host, port):
        pytest.skip(f"Ollama host {host}:{port} not reachable")

    model = os.getenv("OPENAI_DEFAULT_MODEL", "qwen3:0.6b")

    text = collect_async_gen(
        query.call_openai(
            "Reply with a single word: hello.",
            model=model,
            stream=False,
            temperature=0,
        )
    )

    assert isinstance(text, str)
    assert text.strip() != ""
    # Some models include reasoning "<think>...</think>" or return rich metadata; just assert non-empty.


@pytest.mark.integration_llm
def test_openai_streaming_yields_chunks():
    query = pytest.importorskip("chatshop.llm_call.query")

    host = os.getenv("OLLAMA_HOST", "localhost")
    port = int(os.getenv("OLLAMA_PORT", "11434"))

    if not is_port_open(host, port):
        pytest.skip(f"Ollama host {host}:{port} not reachable")

    model = os.getenv("OPENAI_DEFAULT_MODEL", "qwen3:0.6b")

    content = collect_async_gen(
        query.call_openai(
            "Reply with a short greeting.",
            model=model,
            stream=True,
            temperature=0,
        )
    )

    assert isinstance(content, str)
    assert content.strip() != ""


@pytest.mark.integration_llm
def test_ollama_nonstreaming_returns_text():
    query = pytest.importorskip("chatshop.llm_call.query")

    host = os.getenv("OLLAMA_HOST", "localhost")
    port = int(os.getenv("OLLAMA_PORT", "11434"))

    if not is_port_open(host, port):
        pytest.skip(f"Ollama host {host}:{port} not reachable")

    model = os.getenv("OLLAMA_MODEL", "qwen3:0.6b")

    # Use the preconfigured client to honor OLLAMA_HOST from the package
    client = getattr(query, "ollama_client", None)
    if client is None:
        pytest.skip("ollama client not available")

    text = query.call_ollama(
        "Reply with 'hello' only.",
        model=model,
        stream=False,
        client=client,
    )

    assert isinstance(text, str)
    assert text.strip() != ""
    # Some models include reasoning "<think>...</think>" or return rich metadata; just assert non-empty.


@pytest.mark.integration_llm
def test_ollama_streaming_yields_chunks():
    query = pytest.importorskip("chatshop.llm_call.query")

    host = os.getenv("OLLAMA_HOST", "localhost")
    port = int(os.getenv("OLLAMA_PORT", "11434"))

    if not is_port_open(host, port):
        pytest.skip(f"Ollama host {host}:{port} not reachable")

    model = os.getenv("OLLAMA_MODEL", "qwen3:0.6b")

    client = getattr(query, "ollama_client", None)
    if client is None:
        pytest.skip("ollama client not available")

    gen = query.call_ollama(
        "Say a very short hello.",
        model=model,
        stream=True,
        client=client,
    )

    chunks = []
    for chunk in gen:
        if chunk:
            chunks.append(chunk)
        # We only need to confirm streaming yields something
        if len("".join(chunks)) > 0:
            break

    assert len(chunks) > 0
    assert isinstance(chunks[0], str)
    assert chunks[0].strip() != ""