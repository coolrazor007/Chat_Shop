# chatshop-llm-call

Query an LLM via OpenAI-compatible endpoints (e.g., Ollama) with a minimal, testable wrapper.

Source:
- [writing_python_packages/packages/chatshop_llm_call/src/chatshop/llm_call/query.py](writing_python_packages/packages/chatshop_llm_call/src/chatshop/llm_call/query.py)
- [writing_python_packages/packages/chatshop_llm_call/src/chatshop/llm_call/__init__.py](writing_python_packages/packages/chatshop_llm_call/src/chatshop/llm_call/__init__.py)
- [writing_python_packages/packages/chatshop_llm_call/pyproject.toml](writing_python_packages/packages/chatshop_llm_call/pyproject.toml)

## Install

This package targets Python >= 3.8 (see [writing_python_packages/packages/chatshop_llm_call/pyproject.toml](writing_python_packages/packages/chatshop_llm_call/pyproject.toml)).

From the repository root:

```bash
pip install -e writing_python_packages/packages/chatshop_llm_call
# Optional test extras
pip install -e "writing_python_packages/packages/chatshop_llm_call[test]"
```

## Configuration

The package reads runtime configuration from environment variables. A convenient starter file exists at [writing_python_packages/packages/chatshop_llm_call/.env](writing_python_packages/packages/chatshop_llm_call/.env). Typical variables:

- OLLAMA_HOST: host running the Ollama API (default mothership; tests fall back to localhost if unset)
- OLLAMA_PORT: port for the OpenAI-compatible endpoint (default 11434)
- OPENAI_DEFAULT_MODEL: OpenAI model name to use against the OpenAI-compatible endpoint (e.g., qwen3:0.6b)
- OLLAMA_MODEL: default model for direct Ollama calls (e.g., qwen3:0.6b)

Additional envs are supported for specialized routing:
- OLLAMA_HOST_FAST_SUBCONSCIOUS, OLLAMA_HOST_THINKING_SUBCONSCIOUS
- OLLAMA_MODEL_FAST_SUBCONSCIOUS, OLLAMA_MODEL_THINKING_SUBCONSCIOUS

Minimal .env example:

```env
# OpenAI-compatible (Ollama) endpoint
OPENAI_API_KEY=dummy-for-ollama
OPENAI_DEFAULT_MODEL=qwen3:0.6b

# Ollama host
OLLAMA_HOST=mothership
OLLAMA_PORT=11434

# Ollama direct
OLLAMA_MODEL=qwen3:0.6b
```

Note: OPENAI_API_KEY is required by the OpenAI client, but when pointing at Ollama a dummy value is acceptable.

## Quickstart

The public API is re-exported from [writing_python_packages/packages/chatshop_llm_call/src/chatshop/llm_call/__init__.py](writing_python_packages/packages/chatshop_llm_call/src/chatshop/llm_call/__init__.py) as [python.call_openai()](writing_python_packages/packages/chatshop_llm_call/src/chatshop/llm_call/query.py:77) and [python.call_ollama()](writing_python_packages/packages/chatshop_llm_call/src/chatshop/llm_call/query.py:115).

```python
# Non-streaming OpenAI-compatible call (async generator that yields once)
import asyncio
from chatshop.llm_call import call_openai

async def main():
    chunks = []
    async for part in call_openai("Reply with a single word: hello.", stream=False, temperature=0):
        if part:
            chunks.append(part)
    print("".join(chunks))

asyncio.run(main())
```

```python
# Streaming OpenAI-compatible call
import asyncio
from chatshop.llm_call import call_openai

async def main():
    async for chunk in call_openai("Say a short greeting.", stream=True, temperature=0):
        if chunk:
            print(chunk, end="", flush=True)

asyncio.run(main())
```

```python
# Direct Ollama (non-streaming)
from chatshop.llm_call import call_ollama

text = call_ollama("Reply with 'hello' only.", model="qwen3:0.6b", stream=False)
print(text)
```

```python
# Direct Ollama (streaming)
from chatshop.llm_call import call_ollama

gen = call_ollama("Say a very short hello.", model="qwen3:0.6b", stream=True)
for chunk in gen:
    if chunk:
        print(chunk, end="", flush=True)
```

## API reference

- [python.get_openai_client()](writing_python_packages/packages/chatshop_llm_call/src/chatshop/llm_call/query.py:25): Factory that returns an async OpenAI-compatible client pointing to http://<host>:<port>/v1/. Picks OLLAMA_HOST and OLLAMA_PORT from env.
- [python.call_openai()](writing_python_packages/packages/chatshop_llm_call/src/chatshop/llm_call/query.py:77): Async generator that yields text chunks. When stream=False it yields once with the full message.
- [python.call_ollama()](writing_python_packages/packages/chatshop_llm_call/src/chatshop/llm_call/query.py:115): Synchronous API. Returns a string when stream=False, or a Python generator of strings when stream=True.
- [python.initialize_client_ollama()](writing_python_packages/packages/chatshop_llm_call/src/chatshop/llm_call/query.py:58): Creates a configured Ollama client bound to OLLAMA_HOST at port 11434.
- [python.ConfigError](writing_python_packages/packages/chatshop_llm_call/src/chatshop/llm_call/query.py:70): Raised when Ollama is not configured or import is missing.

Import convenience:
- Public symbols are re-exported in [writing_python_packages/packages/chatshop_llm_call/src/chatshop/llm_call/__init__.py](writing_python_packages/packages/chatshop_llm_call/src/chatshop/llm_call/__init__.py), so you can `from chatshop.llm_call import call_openai, call_ollama`.

## Logging and Verbosity

This package uses the standard Python `logging` module. It emits:
- INFO: client setup, selected model/stream mode, call durations
- DEBUG: request payload details (messages/kwargs), streaming chunk sizes, response sizes

How to enable logs in your application:
```python
import logging

# High-level info (recommended for normal debugging)
logging.basicConfig(level=logging.INFO)

# Or verbose debug (includes request payloads; avoid in sensitive contexts)
# logging.basicConfig(level=logging.DEBUG)
```

When used via the example CLI [writing_python_packages/chat.py](writing_python_packages/chat.py:1):
- Use `-v` or `--verbose` for INFO logs
- Use `-d` or `--debug` for DEBUG logs
- Logs go to stderr; the final answer is printed to stdout

Optional timeout for heavy local models:
- You can extend the OpenAI-compatible client timeout via environment:
  ```env
  # e.g., 5 minutes for slow local models
  OPENAI_TIMEOUT=300
  ```
- This is picked up by [python.get_openai_client()](writing_python_packages/packages/chatshop_llm_call/src/chatshop/llm_call/query.py:25) when set; otherwise library defaults are used.

## Running tests

- Unit-like tests: [writing_python_packages/packages/chatshop_llm_call/tests/test_query_factory.py](writing_python_packages/packages/chatshop_llm_call/tests/test_query_factory.py)
- Integration tests (real LLM endpoints): [writing_python_packages/packages/chatshop_llm_call/tests/test_integration_llm.py](writing_python_packages/packages/chatshop_llm_call/tests/test_integration_llm.py)

From the repository root:

```bash
# Ensure dependencies + test extras are installed
pip install -e "writing_python_packages/packages/chatshop_llm_call[test]"

# Integration tests require a reachable Ollama endpoint at OLLAMA_HOST:OLLAMA_PORT
# Run only when you have an Ollama server up (defaults: host=mothership, port=11434)
pytest writing_python_packages/packages/chatshop_llm_call -m "integration_llm"
```

Pytest will load environment from [writing_python_packages/packages/chatshop_llm_call/.env](writing_python_packages/packages/chatshop_llm_call/.env) via project-level configuration.

## Troubleshooting

- Connection refused or timeout when calling an endpoint:
  - Verify OLLAMA_HOST and OLLAMA_PORT
  - Ensure the server is reachable from your machine (e.g., `curl http://mothership:11434/api/tags`)
  - When using [python.call_ollama()](writing_python_packages/packages/chatshop_llm_call/src/chatshop/llm_call/query.py:115), the function will import the `ollama` library if you don’t pass a client. Install the dependency or pass a compatible client.
- Empty responses: Some models include special tokens or metadata; in streaming mode collect and join all chunks.
- To point the OpenAI client at a different host, configure OLLAMA_HOST/PORT or call [python.get_openai_client()](writing_python_packages/packages/chatshop_llm_call/src/chatshop/llm_call/query.py:25) yourself and bypass the module-level defaults.

## License

MIT (see [writing_python_packages/packages/chatshop_llm_call/pyproject.toml](writing_python_packages/packages/chatshop_llm_call/pyproject.toml)).