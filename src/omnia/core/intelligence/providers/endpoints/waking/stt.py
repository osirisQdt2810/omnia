"""A speech-to-text provider for an endpoint a local runtime serves, woken before each call.

The speech twin of :class:`~omnia.core.intelligence.providers.endpoints.waking.RuntimeWakingLLMProvider`
(this package's main class):
omnia-infer, installed from AI settings, transcribes at ``/v1/audio/transcriptions`` through the
same endpoint as its chat models, and its gateway may not be running yet. The hub wraps the
provider of such an endpoint in :class:`RuntimeWakingSTTProvider`, which asks the runtime's
:class:`~omnia.core.system.native_runtimes.wakers.RuntimeWaker` before every call; the waker decides whether
the gateway may start (it refuses with "press Restart" when the learner stopped it).

Every public method and property of :class:`STTProvider` is forwarded EXPLICITLY to the wrapped
provider, never left to the base class's default, which would run on this wrapper and bypass the
wrapped provider's own override (``transcribe_detailed``'s word data); a test enumerates them.
Class-level declarations (``offered_models``, ``display_names``) are not forwarded: they are
read off the registry class, never off a built provider. Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers.stt.phonemes import PhonemeTranscript
from omnia.core.intelligence.providers.stt.provider import (
    DetailedTranscript,
    STTProvider,
    Transcript,
)
from omnia.core.system.native_runtimes.wakers import RuntimeWaker

logger = get_logger("providers")


class RuntimeWakingSTTProvider(STTProvider):
    """Wraps the STT provider of a runtime-served endpoint; ``waker.wake()`` before each call."""

    def __init__(self, inner: STTProvider, waker: RuntimeWaker) -> None:
        self._inner = inner
        self._waker = waker

    @property
    def name(self) -> str:  # type: ignore[override]
        return self._inner.name

    @property
    def requires_api(self) -> bool:  # type: ignore[override]
        return self._inner.requires_api

    @property
    def model(self) -> str:
        return self._inner.model

    def warm(self) -> None:
        try:
            self._waker.wake()
        # Best effort (:meth:`STTProvider.warm`): the take itself says what is wrong.
        except Exception as exc:
            logger.info("providers: a runtime was not woken early: %s", exc)
            return
        self._inner.warm()

    def transcribe(
        self, audio: bytes, *, mime: str = "audio/wav", language: str = ""
    ) -> Transcript:
        self._waker.wake()
        return self._inner.transcribe(audio, mime=mime, language=language)

    def transcribe_detailed(
        self, audio: bytes, *, mime: str = "audio/wav", language: str = ""
    ) -> DetailedTranscript:
        self._waker.wake()
        return self._inner.transcribe_detailed(audio, mime=mime, language=language)

    def transcribe_phonemes(
        self,
        audio: bytes,
        *,
        mime: str = "audio/wav",
        language: str = "",
        reference: str = "",
    ) -> PhonemeTranscript:
        self._waker.wake()
        return self._inner.transcribe_phonemes(
            audio, mime=mime, language=language, reference=reference
        )

    def with_prompt(self, prompt: str) -> STTProvider:
        # The same waker in front of the prompted provider: building it starts nothing.
        return RuntimeWakingSTTProvider(self._inner.with_prompt(prompt), self._waker)

    def pending_download(self) -> str:
        # Asking costs nothing and starts nothing: no wake.
        return self._inner.pending_download()
