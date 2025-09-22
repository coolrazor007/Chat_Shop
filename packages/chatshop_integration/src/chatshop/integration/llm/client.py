from __future__ import annotations

from typing import List, Optional, Callable, AsyncGenerator, Any

from chatshop.core.chat.schemas import MessageDTO
from chatshop.core.chat.ports import LLMPort


CallOpenAIType = Callable[..., AsyncGenerator[str, None]]
CallOllamaType = Callable[..., str]
StripFnType = Callable[[str], str]


class LLMClient(LLMPort):  # type: ignore[misc]
    def __init__(
        self,
        provider: str = "openai",
        strip_thinking: bool = True,
        call_openai_fn: Optional[CallOpenAIType] = None,
        call_ollama_fn: Optional[CallOllamaType] = None,
        strip_fn: Optional[StripFnType] = None,
    ) -> None:
        self.provider = provider
        self.strip_thinking = strip_thinking
        self._call_openai = call_openai_fn
        self._call_ollama = call_ollama_fn
        self._strip_fn = strip_fn

    def _ensure_funcs(self) -> None:
        # Lazy-import defaults only if not injected
        if self.strip_thinking and self._strip_fn is None:
            try:
                from chatshop.strip_thinking.strip import strip_thinking as st  # type: ignore
            except Exception:
                # Fallback: identity function
                st = lambda x: x  # type: ignore[assignment]
            self._strip_fn = st

        if self.provider == "openai" and self._call_openai is None:
            from chatshop.llm_call.query import call_openai as _co  # type: ignore
            self._call_openai = _co

        if self.provider == "ollama" and self._call_ollama is None:
            from chatshop.llm_call.query import call_ollama as _cola  # type: ignore
            self._call_ollama = _cola

    async def generate(self, messages: List[MessageDTO]) -> MessageDTO:
        """
        Produce the next assistant message using the configured provider.
        - For provider=openai: uses chatshop.llm_call.query.call_openai as an async generator.
        - For provider=ollama: uses chatshop.llm_call.query.call_ollama returning a string.
        Optionally strips <think>...</think> content.
        """
        self._ensure_funcs()

        # Choose a prompt: prefer the last user message, otherwise last message content
        last_user = next((m for m in reversed(messages) if m.role == "user"), None)
        prompt = (last_user.content if last_user else (messages[-1].content if messages else ""))

        if self.provider == "openai":
            assert self._call_openai is not None
            # Forward full history as OpenAI-style messages for better context
            history = [m.model_dump() for m in messages]
            content_parts: List[str] = []
            agen = self._call_openai(prompt=prompt, stream=False, messages=history)  # type: ignore[arg-type]
            async for piece in agen:
                if piece:
                    content_parts.append(piece)
            content = "".join(content_parts)
        elif self.provider == "ollama":
            assert self._call_ollama is not None
            content = self._call_ollama(prompt=prompt, stream=False)
        else:
            raise ValueError(f"Unknown provider: {self.provider}")

        if self.strip_thinking and self._strip_fn:
            try:
                content = self._strip_fn(content)
            except Exception:
                # If strip fails, return raw content rather than erroring
                pass

        return MessageDTO(role="assistant", content=content)
