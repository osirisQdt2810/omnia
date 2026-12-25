"""Speech or just noise: a live recording followed by a model that knows no words (ADR-149).

Pure: no ``aqt``/``anki``. The third shape of hearing beside :class:`~.provider.STTProvider` (a
recording in, a transcript out) and :class:`~.streaming.StreamingSTTProvider` (words while they
are spoken): a :class:`SpeechDetector` opens one :class:`SpeechTrack` per listen, which is fed the
microphone's audio and says, window by window, how likely it is speech.

Nothing here blocks: a track opens, sends and reads on threads of its own, and its owner, the
listening thread, only looks at what has been judged so far (:attr:`SpeechTrack.probabilities`)
or whether the track gave up (:attr:`SpeechTrack.failure`).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Sequence


class SpeechTrack(ABC):
    """One listen's speech, followed live."""

    @property
    @abstractmethod
    def window_ms(self) -> float:
        """The audio one probability covers, in milliseconds; 0 until the model listens.

        Window ``n`` is the audio from ``n * window_ms`` after the first sample fed.
        """

    @property
    @abstractmethod
    def probabilities(self) -> Sequence[float]:
        """How likely each window so far is speech (0 to 1), oldest first. It only grows."""

    @property
    @abstractmethod
    def failure(self) -> str:
        """Why it gave up, in the learner's words; ``""`` while it has not."""

    @abstractmethod
    def feed(self, pcm16: bytes) -> None:
        """The next audio: 16-bit little-endian mono at the track's rate. Never blocks."""

    @abstractmethod
    def close(self) -> None:
        """End it; nothing more is judged. Never blocks; safe to call again."""


class SpeechDetector(ABC):
    """A voice-activity model somewhere, opened once per listen."""

    @abstractmethod
    def listen(self, sample_rate: int) -> SpeechTrack:
        """A new track of audio at ``sample_rate`` Hz. Returns at once: the model is reached,
        and loaded if it was not, on the track's own thread."""
