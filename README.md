# Chat Shop Backend (Monorepo)

Open-source starter kit for LLM chat services. Modular FastAPI backend with hexagonal architecture, persistence, and pluggable LLMs (Ollama-first with OpenAI option).

FastAPI backend organized as installable Python packages under `packages/`, following a modular, hexagonal design. Each package is independently testable with pytest.


## Quickstart

- Python 3.12 recommended
- Create a virtual environment, install all workspace packages, run the API, then call it:

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements-local.txt
uvicorn chatshop.api.main:app --reload --host 127.0.0.1 --port 8000
# in another shell:
curl http://127.0.0.1:8000/v1/healthz
curl -X POST http://127.0.0.1:8000/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"messages":[{"role":"user","content":"Hello"}]}'
```

- Optional demo frontend: see [frontend/README.md](frontend/README.md) and serve at http://127.0.0.1:3000


## Why

- Learn and reuse a clean hexagonal architecture for LLM chat backends.
- Start locally with Ollama or switch to OpenAI with a one-line change in [get_chat_service()](packages/chatshop_api/src/chatshop/api/dependencies.py:18).
- Keep the domain pure: chat orchestration lives in [ChatService.chat()](packages/chatshop_core/src/chatshop/core/chat/service.py:13); provider specifics live in [LLMClient.generate()](packages/chatshop_integration/src/chatshop/integration/llm/client.py:47).
- Persist conversations via [Conversation](packages/chatshop_db/src/chatshop/db/models.py:15)/[ChatMessage](packages/chatshop_db/src/chatshop/db/models.py:28), wired at startup by [lifespan](packages/chatshop_api/src/chatshop/api/lifespan.py:8) and [build_engine()](packages/chatshop_db/src/chatshop/db/config.py:9).


## Packages

- chatshop_core: Domain DTOs, ports, and service logic.
- chatshop_config: Centralized settings from .env.
- chatshop_logging: Unified logging configuration.
- chatshop_db: SQLAlchemy 2.x (async) engine config, models, and repository.
- chatshop_integration: Adapters to external services (LLM, etc).
- chatshop_api: FastAPI application (routers, DI, middleware, lifespan).
- chatshop_llm_call (provided): LLM call helpers (OpenAI-compatible/Ollama).
- chatshop_strip_thinking (provided): Strip <think>...</think> from model outputs.


## Key entrypoints (source)

- API factory: [create_app()](packages/chatshop_api/src/chatshop/api/app.py:1)
- API lifespan: [lifespan](packages/chatshop_api/src/chatshop/api/lifespan.py:1)
- API middleware: [install_middleware()](packages/chatshop_api/src/chatshop/api/middleware.py:1)
- Routers: [v1_router](packages/chatshop_api/src/chatshop/api/routers/v1/__init__.py:1), health [router](packages/chatshop_api/src/chatshop/api/routers/v1/health.py:1), chat [post_chat()](packages/chatshop_api/src/chatshop/api/routers/v1/chat.py:1)
- App entry: [app](packages/chatshop_api/src/chatshop/api/main.py:1)
- Core service: [ChatService](packages/chatshop_core/src/chatshop/core/chat/service.py:1) with [MessageDTO](packages/chatshop_core/src/chatshop/core/chat/schemas.py:1)
- DB: [build_engine()](packages/chatshop_db/src/chatshop/db/config.py:1), [get_sessionmaker()](packages/chatshop_db/src/chatshop/db/config.py:1), [Conversation](packages/chatshop_db/src/chatshop/db/models.py:1), [ChatMessage](packages/chatshop_db/src/chatshop/db/models.py:1), [ChatRepository](packages/chatshop_db/src/chatshop/db/repositories/chat_repository.py:1)
- LLM Adapter: [LLMClient](packages/chatshop_integration/src/chatshop/integration/llm/client.py:1) calls [call_openai()](packages/chatshop_llm_call/src/chatshop/llm_call/query.py:159) / [call_ollama()](packages/chatshop_llm_call/src/chatshop/llm_call/query.py:249) and optional [strip_thinking()](packages/chatshop_strip_thinking/src/chatshop/strip_thinking/strip.py:64)


## Prerequisites

- Python 3.12 recommended
- Create and activate a virtual environment (examples below assume `./.venv`)


## Environment setup

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# Install local packages in editable mode
pip install -e packages/chatshop_core
pip install -e packages/chatshop_config
pip install -e packages/chatshop_logging
pip install -e packages/chatshop_db
pip install -e packages/chatshop_integration
pip install -e packages/chatshop_llm_call
pip install -e packages/chatshop_strip_thinking
pip install -e packages/chatshop_api
```

Alternatively, install all workspace packages via [requirements-local.txt](requirements-local.txt:1):
```bash
pip install -r requirements-local.txt
```


## Environment variables

- A default .env is present at repo root. It includes:
  - APP_ENV=local
  - LOG_LEVEL=INFO
  - API_HOST=127.0.0.1
  - API_PORT=8000
  - DB_URL=sqlite+aiosqlite:///./chatshop_dev.db
  - CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
- LLM-related (Ollama-first local):
  - OLLAMA_HOST=127.0.0.1
  - OLLAMA_PORT=11434
  - OLLAMA_MODEL=qwen3:0.6b  # or llama3.2
- LLM-related (OpenAI-compatible / cloud):
  - OPENAI_API_KEY=sk-...
  - OPENAI_DEFAULT_MODEL=gpt-4o-mini  # or your choice
- See [LLMClient](packages/chatshop_integration/src/chatshop/integration/llm/client.py:1) and [llm_call.query](packages/chatshop_llm_call/src/chatshop/llm_call/query.py:1) for how these are used.


## Run the API locally

```bash
# From repo root (venv active)
uvicorn chatshop.api.main:app --reload --host 127.0.0.1 --port 8000
```

Health checks
```bash
curl http://127.0.0.1:8000/v1/healthz
curl http://127.0.0.1:8000/v1/livez
curl http://127.0.0.1:8000/v1/readyz
```

Chat endpoint (non-streaming)
```bash
curl -X POST http://127.0.0.1:8000/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"messages":[{"role":"user","content":"Hello"}]}'
```

OpenAPI docs
- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc


## Ollama-first local setup

```bash
# Install and start Ollama: https://ollama.com
# Pull a small model suitable for demos
ollama pull qwen3:0.6b   # or: ollama pull llama3.2
```

Configure your .env:
```env
OLLAMA_HOST=127.0.0.1
OLLAMA_PORT=11434
OLLAMA_MODEL=qwen3:0.6b
```

Switch the API to use Ollama by default (local-first):
```python
# packages/chatshop_api/src/chatshop/api/dependencies.py
from fastapi import Request
from chatshop.core.chat.service import ChatService
from chatshop.integration.llm.client import LLMClient
from chatshop.db.repositories.chat_repository import ChatRepository

def get_chat_service(request: Request) -> ChatService:
    llm = LLMClient(provider="ollama", strip_thinking=True)
    repo = ChatRepository(request.app.state.sessionmaker)
    return ChatService(llm=llm, repo=repo)
```

OpenAI option
- Set OPENAI_API_KEY and OPENAI_DEFAULT_MODEL in .env.
- Use provider="openai" in [get_chat_service()](packages/chatshop_api/src/chatshop/api/dependencies.py:18) instead.

Optional: env-based provider selection (snippet only; not required)
```python
# packages/chatshop_api/src/chatshop/api/dependencies.py
import os
from fastapi import Request
from chatshop.core.chat.service import ChatService
from chatshop.integration.llm.client import LLMClient
from chatshop.db.repositories.chat_repository import ChatRepository

def get_chat_service(request: Request) -> ChatService:
    provider = os.getenv("LLM_PROVIDER", "openai")  # "openai" or "ollama"
    llm = LLMClient(provider=provider, strip_thinking=True)
    repo = ChatRepository(request.app.state.sessionmaker)
    return ChatService(llm=llm, repo=repo)
```


## Run with Docker (included [Dockerfile](Dockerfile:1))

Build and run:
```bash
docker build -t chatshop-api .
docker run --rm -p 8000:8000 \
  --env-file .env \
  chatshop-api
```

If your Ollama server runs on the host, expose it to the container:
```bash
docker run --rm -p 8000:8000 \
  --env-file .env \
  --add-host=host.docker.internal:host-gateway \
  -e OLLAMA_HOST=host.docker.internal \
  chatshop-api
```

Verify the containerized API:
```bash
curl http://127.0.0.1:8000/v1/healthz
curl -X POST http://127.0.0.1:8000/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"messages":[{"role":"user","content":"Hello"}]}'
```

Persist the dev SQLite DB to your host:
```bash
docker run --rm -p 8000:8000 \
  -v "$(pwd)/chatshop_dev.db:/app/chatshop_dev.db" \
  --env-file .env \
  chatshop-api
```


## Demo Frontend (optional)

A minimal static frontend lives in [frontend/README.md](frontend/README.md). Quickstart:

```bash
cd frontend
python3 -m http.server 3000
# Open http://127.0.0.1:3000 and set API Base URL to http://127.0.0.1:8000/v1
```

Server-side CORS is enabled via [install_middleware()](packages/chatshop_api/src/chatshop/api/middleware.py:6). Ensure your origin is allowed in `.env` (CORS_ORIGINS).


## Testing

- Per-package tests:
```bash
pytest -q packages/chatshop_core/tests
pytest -q packages/chatshop_config/tests
pytest -q packages/chatshop_logging/tests
pytest -q packages/chatshop_db/tests
pytest -q packages/chatshop_integration/tests
pytest -q packages/chatshop_api/tests
```
- Entire repo:
```bash
pytest -q
```
- Skip networked LLM integration tests (when Ollama is not running):
```bash
pytest -q -m "not integration_llm"
```


## Troubleshooting

- "docker: command not found" on WSL2: enable Docker Desktop WSL2 integration (https://docs.docker.com/go/wsl2/).
- If startup fails due to LLM connectivity, ensure OLLAMA_HOST or OPENAI_API_KEY is set in [.env](.env:1) and reachable (for Docker, see host mapping above).
- If opening the frontend directly as file://..., the Origin will be null and CORS will block requests. Serve it at http://127.0.0.1:3000 or add your origin to CORS_ORIGINS.


## Notes

- Default provider is "openai" in [get_chat_service()](packages/chatshop_api/src/chatshop/api/dependencies.py:18). For local-first demos switch to "ollama" (see snippet above).
- The API lifespan wires a SQLite database by default. Set DB_URL in .env to use a different database.
- Privacy/dev data: The default DB file (chatshop_dev.db) stores chat messages locally. Intended for local development—avoid PII and rotate/delete as needed.
- The core domain layer has no framework or DB dependencies; everything is composed at the API boundary via dependencies.


## Contributing

Contributions are welcome via PRs. Please:
- Run tests (see commands above) and add coverage for new behavior.
- Keep boundaries clean: domain in chatshop_core; adapters in integration/db/api.


## License

MIT


## Roadmap

- Add streaming chat endpoints (SSE/WebSocket).
- Env-based LLM provider selection (e.g., LLM_PROVIDER=ollama|openai) consumed in [dependencies.get_chat_service()](packages/chatshop_api/src/chatshop/api/dependencies.py:18).
- Docker Compose example (API + Ollama).
- Client SDK examples (TypeScript/Python).
