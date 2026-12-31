"""Provider decorators that record a usage row for every generation (best-effort, never raising)."""

from __future__ import annotations

import contextlib
from collections.abc import Iterator, Sequence
from typing import Any, Optional

from omnia.core.intelligence.providers.hub.usage.recorder import UsageRecorder
from omnia.core.intelligence.providers.hub.usage.sound_source import SoundSource
from omnia.core.intelligence.providers.llm.chat import ChatMessage, ChatTurn, ToolSpec
from omnia.core.intelligence.providers.llm.context_window import ContextWindow
from omnia.core.intelligence.providers.llm.provider import (
    ChatStreamItem,
    LLMProvider,
    PromptParts,
    StreamChunk,
)
from omnia.core.intelligence.providers.tts.provider import TTSProvider
from omnia.core.intelligence.providers.tts.speed import NORMAL

# The sampling temperature every recorded generation has used since this wrapper was written.
#
# It is a LITERAL, and keeping it is deliberate. The base declares ``temperature: Optional[float]
# = None`` and every concrete provider reads ``self._temperature if temperature is None else
# temperature``, so passing ``None`` through would honour the user's configured per-provider
# temperature — which is what this wrapper arguably should do, and what an earlier revision of
# this change made it do. It was reverted: the configured DEFAULT is itself 0.7, so at defaults
# nothing differs, and the only people the "fix" reaches are those who deliberately set another
# value and would find their model's output changing under them because a throughput change
# shipped. Un-breaking it is a real improvement and belongs in its own change, with a release
# note. Applied to every text method so the batched, cached and plain paths sample alike.
_RECORDED_TEMPERATURE = 0.7


class RecordingLLMProvider(LLMProvider):
    """Wraps an :class:`LLMProvider`, recording usage after each successful generation.

    ``name`` / ``requires_api`` proxy the wrapped provider so the wrapper is a transparent
    substitute. Recording is best-effort: a failing recorder never breaks generation.

    Text and image generation use DIFFERENT models on the same provider (e.g. Gemini Vertex's
    ``text_model`` vs ``image_model``), so each kind is recorded under its own model — otherwise
    an image call would be logged under the text model, polluting the Image usage table with a
    text-model row.

    ``provider`` is the CONFIGURED id the calls are counted under (``custom:<label>``,
    ``openrouter``): several ids share one class, so the wrapped provider's name, which stands in
    when none is given, cannot tell them apart.
    """

    def __init__(
        self,
        wrapped: LLMProvider,
        recorder: UsageRecorder,
        *,
        model: str,
        image_model: str = "",
        provider: str = "",
    ) -> None:
        self._wrapped = wrapped
        self._recorder = recorder
        self._model = model
        self._image_model = image_model
        self._provider = provider

    @property
    def name(self) -> str:  # type: ignore[override]
        return self._wrapped.name

    @property
    def requires_api(self) -> bool:  # type: ignore[override]
        return self._wrapped.requires_api

    @property
    def supports_tools(self) -> bool:  # type: ignore[override]
        return self._wrapped.supports_tools

    def context_window(self, model: str = "") -> ContextWindow:
        """The wrapped provider's window; a read, not a generation, so nothing is recorded."""
        return self._wrapped.context_window(model)

    def generate_text(
        self,
        prompt: str,
        *,
        system: Optional[str] = None,
        temperature: Optional[float] = _RECORDED_TEMPERATURE,
        max_tokens: Optional[int] = None,
    ) -> str:
        # Take the usage as the call's RETURN VALUE, not off the wrapped provider's shared
        # last_usage attribute: two overlapping generations on the same cached instance would
        # otherwise clobber that attribute and misattribute each other's token counts. We still
        # proxy it onto self.last_usage for external readers (that attribute alone stays racy for
        # them, but recording no longer depends on it).
        result, usage = self._wrapped.generate_text_with_usage(
            prompt, system=system, temperature=temperature, max_tokens=max_tokens
        )
        self.last_usage = usage
        self._record(
            kind="text",
            model=self._model,
            in_chars=len(prompt) + len(system or ""),
            out_chars=len(result),
            usage=usage,
        )
        return result

    def generate_cached_text(
        self,
        parts: PromptParts,
        *,
        system: Optional[str] = None,
        temperature: Optional[float] = _RECORDED_TEMPERATURE,
        max_tokens: Optional[int] = None,
    ) -> tuple[str, Optional[dict[str, int]]]:
        """Forward a prefix-cacheable generation, recording it like any other text call.

        Forwarded EXPLICITLY rather than left to the base's default. The default would call
        ``self.generate_text_with_usage`` — this wrapper's — and so would silently bypass a
        wrapped provider's own override, sending the plain concatenated prompt and losing the
        cache marker with no error anywhere. Every public generation method must reach the
        wrapped instance's own implementation; a test enumerates them to keep it that way.
        """
        result, usage = self._wrapped.generate_cached_text(
            parts, system=system, temperature=temperature, max_tokens=max_tokens
        )
        self.last_usage = usage
        self._record(
            kind="text",
            model=self._model,
            in_chars=len(parts.joined()) + len(system or ""),
            out_chars=len(result),
            usage=usage,
        )
        return result, usage

    def generate_json(
        self,
        parts: PromptParts,
        *,
        schema: dict[str, Any],
        system: Optional[str] = None,
        temperature: Optional[float] = _RECORDED_TEMPERATURE,
        max_tokens: Optional[int] = None,
    ) -> tuple[str, Optional[dict[str, int]]]:
        """Forward a schema-shaped generation, recording it like any other text call.

        Forwarded EXPLICITLY for the same reason as :meth:`generate_cached_text`: the base
        default would delegate to this wrapper's own ``generate_cached_text`` and so never enter
        the wrapped provider's JSON-mode override — the schema would be silently dropped and the
        request would go out in the wrong shape with nothing to show for it.
        """
        result, usage = self._wrapped.generate_json(
            parts,
            schema=schema,
            system=system,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        self.last_usage = usage
        self._record(
            kind="text",
            model=self._model,
            in_chars=len(parts.joined()) + len(system or ""),
            out_chars=len(result),
            usage=usage,
        )
        return result, usage

    def stream_text(
        self,
        parts: PromptParts,
        *,
        system: Optional[str] = None,
        temperature: Optional[float] = _RECORDED_TEMPERATURE,
        max_tokens: Optional[int] = None,
    ) -> Iterator[StreamChunk]:
        """Forward a streamed generation, recording it ONCE when the stream ends (ADR-050).

        Forwarded explicitly, like :meth:`generate_cached_text`: the base default would run a
        buffered call through this wrapper and never enter the wrapped provider's streaming
        override. The row is written when the stream finishes OR when the reader stops early
        (closing this generator — a learner's Stop), counting the text that actually arrived:
        the provider was paid for it either way. For the same reason a stream that fails AFTER
        text arrived is recorded too (a mid-stream upstream error is routine on aggregators).
        Only a stream that fails before producing anything records nothing, exactly as a failed
        buffered call records nothing.
        """
        stream = self._wrapped.stream_text(
            parts, system=system, temperature=temperature, max_tokens=max_tokens
        )
        out_chars = 0
        usage: Optional[dict[str, int]] = None
        failed = False
        try:
            for chunk in stream:
                out_chars += len(chunk.text)
                usage = chunk.usage if chunk.usage is not None else usage
                yield chunk
        except Exception:
            failed = True
            raise
        finally:
            close = getattr(stream, "close", None)
            if callable(close):
                close()
            self.last_usage = usage
            if not failed or out_chars:
                self._record(
                    kind="text",
                    model=self._model,
                    in_chars=len(parts.joined()) + len(system or ""),
                    out_chars=out_chars,
                    usage=usage,
                )

    def chat_with_tools(
        self,
        messages: Sequence[ChatMessage],
        tools: Sequence[ToolSpec],
        *,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> ChatTurn:
        """Forward a chat with tools (ADR-070), recording it as one text call.

        ``temperature`` passes through as given (``None``: the provider's configured default):
        the literal the older methods keep is about not changing what they sampled with, and a
        method that did not exist before has nothing to keep.
        """
        turn = self._wrapped.chat_with_tools(
            messages, tools, temperature=temperature, max_tokens=max_tokens
        )
        self.last_usage = turn.usage
        self._record(
            kind="text",
            model=self._model,
            in_chars=self._chars(messages),
            out_chars=len(turn.text),
            usage=turn.usage,
        )
        return turn

    def stream_chat_with_tools(
        self,
        messages: Sequence[ChatMessage],
        tools: Sequence[ToolSpec],
        *,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> Iterator[ChatStreamItem]:
        """Forward a streamed chat with tools, recording it ONCE when it ends (as
        :meth:`stream_text`: an early stop, or a failure after text arrived, is recorded too).
        """
        stream = self._wrapped.stream_chat_with_tools(
            messages, tools, temperature=temperature, max_tokens=max_tokens
        )
        out_chars = 0
        usage: Optional[dict[str, int]] = None
        failed = False
        try:
            for item in stream:
                if isinstance(item, ChatTurn):
                    usage = item.usage if item.usage is not None else usage
                else:
                    out_chars += len(item.text)
                    usage = item.usage if item.usage is not None else usage
                yield item
        except Exception:
            failed = True
            raise
        finally:
            close = getattr(stream, "close", None)
            if callable(close):
                close()
            self.last_usage = usage
            if not failed or out_chars:
                self._record(
                    kind="text",
                    model=self._model,
                    in_chars=self._chars(messages),
                    out_chars=out_chars,
                    usage=usage,
                )

    @staticmethod
    def _chars(messages: Sequence[ChatMessage]) -> int:
        return sum(len(message.content) for message in messages)

    def generate_image(self, prompt: str, *, size: str = "1024x1024") -> bytes:
        result, usage = self._wrapped.generate_image_with_usage(prompt, size=size)
        self.last_usage = usage
        # Record under the IMAGE model (falling back to the text model only when none is
        # configured) so an image call never shows up as a text-model row.
        self._record(
            kind="image",
            model=self._image_model or self._model,
            in_chars=len(prompt),
            out_chars=len(result),
            usage=usage,
        )
        return result

    def _record(
        self,
        *,
        kind: str,
        model: str,
        in_chars: int,
        out_chars: int,
        usage: Optional[dict] = None,
    ) -> None:
        # Best-effort: usage tracking must never break a generation. Swallow any recorder
        # failure (a corrupt/locked file, a disk error) rather than surface it to the user.
        counts = usage if isinstance(usage, dict) else {}
        with contextlib.suppress(Exception):
            self._recorder.record(
                kind=kind,
                provider=self._provider or self._wrapped.name,
                model=model or "(default)",
                in_chars=in_chars,
                out_chars=out_chars,
                in_tokens=int(counts.get("in", 0)),
                out_tokens=int(counts.get("out", 0)),
            )


class RecordingTTSProvider(TTSProvider):
    """Wraps a :class:`TTSProvider`, recording usage after each synthesis.

    ``audio_ext`` / ``name`` / ``requires_api`` proxy the wrapped provider. A call is counted
    under ``source``'s configured provider and model (the wrapped provider's name, and no model,
    without one) and the voice it is heard in. Recording never raises into the call.
    """

    def __init__(
        self,
        wrapped: TTSProvider,
        recorder: UsageRecorder,
        source: Optional[SoundSource] = None,
    ) -> None:
        self._wrapped = wrapped
        self._recorder = recorder
        self._source = source or SoundSource(wrapped.name)

    @property
    def name(self) -> str:  # type: ignore[override]
        return self._wrapped.name

    @property
    def audio_ext(self) -> str:  # type: ignore[override]
        return self._wrapped.audio_ext

    @property
    def requires_api(self) -> bool:  # type: ignore[override]
        return self._wrapped.requires_api

    def synthesize(
        self,
        text: str,
        *,
        lang: Optional[str] = None,
        voice: Optional[str] = None,
        speed: float = NORMAL,
    ) -> bytes:
        audio = self._wrapped.synthesize(text, lang=lang, voice=voice, speed=speed)
        # Best-effort: recording must never break synthesis (see RecordingLLMProvider).
        with contextlib.suppress(Exception):
            self._recorder.record(
                kind="sound",
                provider=self._source.provider,
                model=self._source.model,
                voice=self._source.spoken(voice or ""),
                in_chars=len(text),
                out_chars=len(audio),
            )
        return audio
