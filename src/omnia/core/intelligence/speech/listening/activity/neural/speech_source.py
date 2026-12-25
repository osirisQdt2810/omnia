"""Where a listen gets its voice-activity model, and who is told when it does without it."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

from omnia.core.intelligence.providers.stt.voice_activity import SpeechDetector

if TYPE_CHECKING:
    from omnia.core.intelligence.speech.listening.endpointing import NoiseHandling


class SpeechSource(Protocol):
    """What the owner of a :class:`~omnia.core.intelligence.speech.listening.runtime.TurnListener` hands it for the AI mode."""

    def detector(self, noise: NoiseHandling) -> SpeechDetector:
        """The model ``noise`` asks for (its endpoint, model and mode). Called on the main
        thread as a listen starts: never blocks."""

    def fell_back(self, reason: str) -> None:
        """A listen judges as Robust because of ``reason``. Main thread; once per listen."""
