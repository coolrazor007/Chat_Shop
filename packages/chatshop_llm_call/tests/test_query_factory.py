import pytest
import os
from chatshop.llm_call import query
from openai import AsyncOpenAI


def test_get_openai_client_returns_instance():
    """Ensure get_openai_client returns an AsyncOpenAI instance with correct base_url from .env."""
    client = query.get_openai_client()
    assert isinstance(client, AsyncOpenAI)
    # Should reflect OLLAMA_HOST from .env (mothership) and default port
    assert str(client.base_url).startswith("http://mothership:")


def test_get_openai_client_with_env():
    """Ensure get_openai_client picks up values from .env when present."""
    client = query.get_openai_client()
    assert isinstance(client, AsyncOpenAI)
    # Should reflect OLLAMA_HOST from .env (mothership)
    assert str(client.base_url).startswith("http://mothership:")


def test_get_openai_client_error(monkeypatch):
    """Simulate error during client creation and ensure it raises."""
    class DummyAsyncOpenAI:
        def __init__(self, *args, **kwargs):
            raise RuntimeError("Simulated failure")

    monkeypatch.setattr(query, "AsyncOpenAI", DummyAsyncOpenAI)

    with pytest.raises(RuntimeError, match="Simulated failure"):
        query.get_openai_client()