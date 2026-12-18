"""A provider for an endpoint a local runtime serves: it wakes the runtime before each call.

omnia-infer, installed from AI settings, is reached through an ordinary OpenAI-compatible endpoint
(ADR-049). Its gateway is a process on this machine that may not be running yet — Anki has just
started, or it crashed — and the learner may have stopped it on purpose. The hub therefore wraps
the provider of such an endpoint in :class:`RuntimeWakingLLMProvider`, which asks the runtime's
:class:`~omnia.core.system.native_runtimes.wakers.RuntimeWaker` before every call. The waker decides: it starts
the gateway when the learner left it running, and raises "stopped — press Restart" when they did
not. Nothing else about the call changes.

Every public generation method is forwarded EXPLICITLY to the same method of the wrapped
provider, never left to the base class's default: that default would run on this wrapper and
call its other methods, bypassing the wrapped provider's own override (the reason the usage
recorder forwards each one too). A test enumerates the interface to keep it so. Pure: no
``aqt``/``anki``.

Modules:

- ``stt``: :class:`~.stt.RuntimeWakingSTTProvider`, the same wrapper for speech to text.
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from typing import Any, Optional

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.llm.chat import ChatMessage, ChatTurn, ToolSpec
from omnia.core.intelligence.providers.llm.context_window import ContextWindow
from omnia.core.intelligence.providers.llm.provider import (
    ChatStreamItem,
    LLMProvider,
    PromptParts,
    StreamChunk,
)
from omnia.core.system.native_runtimes.wakers import RuntimeWaker


class RuntimeWakingLLMProvider(LLMProvider):
    """Wraps the provider of a runtime-served endpoint; ``waker.wake()`` runs before each call."""

    def __init__(self, inner: LLMProvider, waker: RuntimeWaker) -> None:
        self._inner = inner
        self._waker = waker

    @property
    def name(self) -> str:  # type: ignore[override]
        return self._inner.name

    @property
    def requires_api(self) -> bool:  # type: ignore[override]
        return self._inner.requires_api

    @property
    def supports_tools(self) -> bool:  # type: ignore[override]
        return self._inner.supports_tools

    def context_window(self, model: str = "") -> ContextWindow:
        """Wake, then read the wrapped provider's window: a runtime not yet started would
        answer nothing. A refused wake is "unknown" (the read never raises); the call that
        follows says why."""
        try:
            self._waker.wake()
        except ProviderError:
            return ContextWindow()
        return self._inner.context_window(model)

    def generate_text(
        self,
        prompt: str,
        *,
        system: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> str:
        self._waker.wake()
        return self._inner.generate_text(
            prompt, system=system, temperature=temperature, max_tokens=max_tokens
        )

    def generate_text_with_usage(
        self,
        prompt: str,
        *,
        system: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> tuple[str, Optional[dict[str, int]]]:
        self._waker.wake()
        return self._inner.generate_text_with_usage(
            prompt, system=system, temperature=temperature, max_tokens=max_tokens
        )

    def generate_cached_text(
        self,
        parts: PromptParts,
        *,
        system: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> tuple[str, Optional[dict[str, int]]]:
        self._waker.wake()
        return self._inner.generate_cached_text(
            parts, system=system, temperature=temperature, max_tokens=max_tokens
        )

    def generate_json(
        self,
        parts: PromptParts,
        *,
        schema: dict[str, Any],
        system: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> tuple[str, Optional[dict[str, int]]]:
        self._waker.wake()
        return self._inner.generate_json(
            parts,
            schema=schema,
            system=system,
            temperature=temperature,
            max_tokens=max_tokens,
        )

    def stream_text(
        self,
        parts: PromptParts,
        *,
        system: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> Iterator[StreamChunk]:
        """Wake, then yield the wrapped stream (lazily: nothing runs until it is read)."""
        self._waker.wake()
        yield from self._inner.stream_text(
            parts, system=system, temperature=temperature, max_tokens=max_tokens
        )

    def chat_with_tools(
        self,
        messages: Sequence[ChatMessage],
        tools: Sequence[ToolSpec],
        *,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> ChatTurn:
        self._waker.wake()
        return self._inner.chat_with_tools(
            messages, tools, temperature=temperature, max_tokens=max_tokens
        )

    def stream_chat_with_tools(
        self,
        messages: Sequence[ChatMessage],
        tools: Sequence[ToolSpec],
        *,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> Iterator[ChatStreamItem]:
        """Wake, then yield the wrapped stream (lazily, as :meth:`stream_text`)."""
        self._waker.wake()
        yield from self._inner.stream_chat_with_tools(
            messages, tools, temperature=temperature, max_tokens=max_tokens
        )

    def generate_image(self, prompt: str, *, size: str = "1024x1024") -> bytes:
        self._waker.wake()
        return self._inner.generate_image(prompt, size=size)

    def generate_image_with_usage(
        self, prompt: str, *, size: str = "1024x1024"
    ) -> tuple[bytes, Optional[dict[str, int]]]:
        self._waker.wake()
        return self._inner.generate_image_with_usage(prompt, size=size)
