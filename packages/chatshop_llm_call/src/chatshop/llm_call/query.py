import os
import json
import logging
from typing import Generator, Union, Dict, Any, AsyncGenerator, Optional
from openai import AsyncOpenAI
import ollama
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)

# -------------------------------------------------------------------
# Optional environment loading (.env)
# -------------------------------------------------------------------
try:
    from dotenv import load_dotenv, find_dotenv  # type: ignore
except Exception:  # pragma: no cover - optional dependency handling
    load_dotenv = None
    find_dotenv = None

def _load_env_optional() -> None:
    """Load environment variables from .env files if present.

    Priority:
    1) Nearest .env discovered from current working directory upwards.
    2) writing_python_packages/.env located relative to CWD or this file location.

    Does nothing if python-dotenv is unavailable.
    """
    if load_dotenv is None:
        return

    # 1) Load nearest .env from CWD upwards
    try:
        if find_dotenv:
            default_env = find_dotenv(usecwd=True)
            if default_env:
                load_dotenv(default_env, override=False)
    except Exception:
        pass

    # 2) Try repo-level writing_python_packages/.env in a few likely locations
    try:
        candidates = []
        cwd = Path(os.getcwd())
        for p in [cwd, *cwd.parents]:
            candidates.append(p / "writing_python_packages" / ".env")

        here = Path(__file__).resolve()
        for p in [here.parent, *here.parents]:
            candidates.append(p / "writing_python_packages" / ".env")

        seen = set()
        for c in candidates:
            try:
                c = c.resolve()
            except Exception:
                continue
            key = str(c)
            if key in seen:
                continue
            seen.add(key)
            if c.exists():
                load_dotenv(c, override=False)
                break
    except Exception:
        pass

_load_env_optional()

# -------------------------------------------------------------------
# Environment-driven defaults for models and hosts
# -------------------------------------------------------------------
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "deepseek-r1:1.5b")
OLLAMA_MODEL_FAST_SUBCONSCIOUS = os.getenv("OLLAMA_MODEL_FAST_SUBCONSCIOUS", "deepseek-r1:1.5b")
OLLAMA_MODEL_THINKING_SUBCONSCIOUS = os.getenv("OLLAMA_MODEL_THINKING_SUBCONSCIOUS", "deepseek-r1:1.5b")

OLLAMA_HOST = os.getenv("OLLAMA_HOST", "mothership")
OLLAMA_HOST_FAST_SUBCONSCIOUS = os.getenv("OLLAMA_HOST_FAST_SUBCONSCIOUS", "mothership")
OLLAMA_HOST_THINKING_SUBCONSCIOUS = os.getenv("OLLAMA_HOST_THINKING_SUBCONSCIOUS", "mothership")

# -------------------------------------------------------------------
# Async OpenAI clients pointing to Ollama endpoints
# -------------------------------------------------------------------
def get_openai_client(base_host: Optional[str] = None, port: Optional[str] = None) -> AsyncOpenAI:
    """
    Factory function to create an AsyncOpenAI client.

    Args:
        base_host (str): Host for the OpenAI-compatible API. Defaults to OLLAMA_HOST.
        port (str): Port for the API. Defaults to 11434.

    Returns:
        AsyncOpenAI: Configured client instance.
    """
    # Revert to the original, known-good base_url behavior
    base_host = base_host or os.getenv("OLLAMA_HOST", "localhost")
    port = port or os.getenv("OLLAMA_PORT", "11434")
    base_url = f"http://{base_host}:{port}/v1/"

    # Optional timeout override for slow local models (seconds)
    timeout_env = os.getenv("OPENAI_TIMEOUT")

    try:
        if timeout_env:
            try:
                timeout = float(timeout_env)
            except ValueError:
                timeout = None
        else:
            timeout = None

        if timeout is not None and timeout > 0:
            client = AsyncOpenAI(
                base_url=base_url,
                api_key=os.environ.get("OPENAI_API_KEY", "dummy-key-for-ollama"),
                timeout=timeout,
            )
            logger.info("Successfully created AsyncOpenAI client with base_url=%s timeout=%.1fs", base_url, timeout)
        else:
            client = AsyncOpenAI(
                base_url=base_url,
                api_key=os.environ.get("OPENAI_API_KEY", "dummy-key-for-ollama"),
            )
            logger.info("Successfully created AsyncOpenAI client with base_url=%s", base_url)

        return client
    except Exception as e:
        logger.error("Failed to create AsyncOpenAI client: %s", e, exc_info=True)
        raise


openai_client = get_openai_client(OLLAMA_HOST)
openai_client_fast_subconscious = get_openai_client(OLLAMA_HOST_FAST_SUBCONSCIOUS)
openai_client_thinking_subconscious = get_openai_client(OLLAMA_HOST_THINKING_SUBCONSCIOUS)

# -------------------------------------------------------------------
# Ollama client initialization
# -------------------------------------------------------------------
def initialize_client_ollama() -> ollama.Client:
    """Initialize and return an Ollama client connection."""
    try:
        return ollama.Client(host=f"http://{OLLAMA_HOST}:11434")
    except Exception as e:
        logger.error("Failed to initialize Ollama client: %s", e, exc_info=True)
        if "Connection refused" in str(e):
            logger.critical("OLLAMA_HOST not set or Ollama not running!!")
        raise

ollama_client = initialize_client_ollama()

class ConfigError(RuntimeError):
    """Raised when configuration or client setup fails."""
    pass

# -------------------------------------------------------------------
# OpenAI (proxied through Ollama) call
# -------------------------------------------------------------------
async def call_openai(
    prompt: str,
    model: Optional[str] = None,
    stream: bool = False,
    messages: Optional[list] = None,
    system_prompt: Optional[str] = None,
    temperature: float = 0.2,
    max_tokens: int = 1500,
    top_p: Optional[float] = None,
    presence_penalty: Optional[float] = None,
    frequency_penalty: Optional[float] = None,
    stop: Optional[Union[str, list]] = None,
    seed: Optional[int] = None,
    user: Optional[str] = None,
    **kwargs
) -> AsyncGenerator[str, None]:
    """
    Call OpenAI (proxied through Ollama) using AsyncOpenAI client.

    Supported LLM params (forwarded when provided): temperature, max_tokens, top_p,
    presence_penalty, frequency_penalty, stop, seed, user.
    Always returns an async generator; when stream=False it yields once with the full message.
    """
    model = model or os.getenv("OPENAI_DEFAULT_MODEL", "gpt-4o-mini")

    # Build messages from prompt/system_prompt unless caller provided messages
    if messages is None:
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

    # Assemble payload with explicit args taking precedence over kwargs
    payload: Dict[str, Any] = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    for k, v in (
        ("top_p", top_p),
        ("presence_penalty", presence_penalty),
        ("frequency_penalty", frequency_penalty),
        ("stop", stop),
        ("seed", seed),
        ("user", user),
    ):
        if v is not None:
            payload[k] = v

    # kwargs may include advanced features like tools, response_format, etc.
    final_kwargs = {**kwargs, **payload}

    # Logging (sanitized)
    try:
        logger.info("call_openai model=%s stream=%s", model, stream)
        logger.debug("call_openai messages=%s kwargs=%s", messages, {k: v for k, v in final_kwargs.items() if k != "messages"})
    except Exception:
        pass

    start_time = datetime.now()
    try:
        if stream:
            logger.debug("Creating streaming chat.completions.create request")
            stream_resp = await openai_client.chat.completions.create(
                stream=True,
                **final_kwargs
            )
            async for chunk in stream_resp:
                piece = chunk.choices[0].delta.content or ""
                if piece:
                    logger.debug("Received stream chunk chars=%d", len(piece))
                yield piece
            logger.info("call_openai stream completed in %.3fs", (datetime.now() - start_time).total_seconds())
        else:
            logger.debug("Creating non-streaming chat.completions.create request")
            resp = await openai_client.chat.completions.create(
                **final_kwargs
            )
            content = resp.choices[0].message.content
            logger.debug("Received response chars=%d", len(content) if content else 0)
            logger.info("call_openai completed in %.3fs", (datetime.now() - start_time).total_seconds())
            yield content
    except Exception as e:
        logger.error("Error during OpenAI call: %s", e, exc_info=True)
        raise

# -------------------------------------------------------------------
# Ollama call
# -------------------------------------------------------------------
def call_ollama(
    prompt: str,
    model: Optional[str] = None,
    stream: bool = False,
    client: Optional[Any] = None,
    temperature: float = 0.2,
    max_tokens: int = 1500,
    top_p: Optional[float] = None,
    top_k: Optional[int] = None,
    stop: Optional[Union[str, list]] = None,
    seed: Optional[int] = None,
    repeat_penalty: Optional[float] = None,
    num_ctx: Optional[int] = None,
    system: Optional[str] = None,
    options: Optional[Dict[str, Any]] = None,
    **kwargs
) -> Union[str, Generator[str, None, None]]:
    """
    Call Ollama either via Python library or provided client.

    Supported LLM params (mapped to Ollama 'options'): temperature, max_tokens->num_predict,
    top_p, top_k, stop, seed, repeat_penalty, num_ctx. You may also pass an 'options' dict
    which will be merged (explicit args take precedence).
    """
    model = model or OLLAMA_MODEL
    logger.info("call_ollama model=%s stream=%s", model, stream)
    logger.debug(
        "call_ollama kwargs=%s prompt_chars=%d",
        {k: ("<omitted>" if k == "prompt" else v) for k, v in kwargs.items()},
        len(prompt) if prompt else 0
    )

    try:
        import ollama as ollama_lib  # type: ignore
        client = client or ollama_lib
    except ImportError:
        if client is None:
            raise ConfigError("Ollama client not available; pass a client or install the 'ollama' package")

    if client is None:
        raise ConfigError("Ollama not configured correctly")

    # Build options
    opts: Dict[str, Any] = dict(options or {})
    # Merge any options provided via kwargs["options"]
    if "options" in kwargs and isinstance(kwargs["options"], dict):
        # Explicit function args override user-supplied options on conflicts
        user_opts = kwargs.pop("options")
        opts = {**user_opts, **opts}

    # Apply explicit defaults/overrides
    if temperature is not None:
        opts["temperature"] = temperature
    if max_tokens is not None:
        opts["num_predict"] = max_tokens
    if top_p is not None:
        opts["top_p"] = top_p
    if top_k is not None:
        opts["top_k"] = top_k
    if seed is not None:
        opts["seed"] = seed
    if repeat_penalty is not None:
        opts["repeat_penalty"] = repeat_penalty
    if num_ctx is not None:
        opts["num_ctx"] = num_ctx

    # Optional extra penalties supported by newer Ollama versions, if provided in kwargs
    for opt_name in ("presence_penalty", "frequency_penalty", "mirostat", "mirostat_tau", "mirostat_eta"):
        if opt_name in kwargs and kwargs[opt_name] is not None:
            opts[opt_name] = kwargs.pop(opt_name)

    # Normalize stop tokens
    if stop is not None:
        if isinstance(stop, str):
            opts["stop"] = [stop]
        elif isinstance(stop, (list, tuple)):
            opts["stop"] = list(stop)
        else:
            opts["stop"] = [str(stop)]

    # Assemble call kwargs
    gen_kwargs: Dict[str, Any] = {
        "model": model,
        "prompt": prompt,
        "stream": stream,
        "options": opts if opts else None,
    }
    if system:
        gen_kwargs["system"] = system

    # Allow select passthrough parameters that the library supports
    for passthrough in ("images", "format", "context", "template", "keep_alive"):
        if passthrough in kwargs:
            gen_kwargs[passthrough] = kwargs.pop(passthrough)

    start_time = datetime.now()

    try:
        if stream:
            def _stream() -> Generator[str, None, None]:
                gen = client.generate(**{k: v for k, v in gen_kwargs.items() if v is not None})
                for chunk in gen:
                    if isinstance(chunk, (str, bytes)):
                        piece = chunk.decode() if isinstance(chunk, bytes) else chunk
                    elif isinstance(chunk, dict):
                        # Newer ollama returns dicts with 'response' during streaming
                        piece = chunk.get("response") or chunk.get("text", "")
                    else:
                        piece = str(chunk)
                    if piece:
                        logger.debug("Received Ollama stream chunk chars=%d", len(piece))
                    yield piece
                logger.info("call_ollama stream completed in %.3fs", (datetime.now() - start_time).total_seconds())
            return _stream()
        else:
            res = client.generate(**{k: v for k, v in gen_kwargs.items() if v is not None})
            if isinstance(res, dict):
                text = res.get("response") or res.get("text") or json.dumps(res)
            else:
                text = str(res)
            logger.debug("Received Ollama response chars=%d", len(text) if text else 0)
            logger.info("call_ollama completed in %.3fs", (datetime.now() - start_time).total_seconds())
            return text
    except Exception as e:
        logger.error("Error during Ollama call: %s", e, exc_info=True)
        raise