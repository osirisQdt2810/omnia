"""A voice-activity model whose answers a test decides."""

from __future__ import annotations

from collections.abc import Callable

from omnia.core.intelligence.providers.stt.voice_activity import (
    SpeechDetector,
    SpeechTrack,
)

WINDOW_MS = 32.0


class FakeTrack(SpeechTrack):
    """Judges each whole window of what it is fed, ``behind`` windows late."""

    def __init__(self, rate: int, says: Callable[[int], float], behind: int = 0):
        self._window = int(rate * WINDOW_MS / 1000) * 2
        self._says = says
        self._behind = behind
        self.fed = 0
        self.broken = ""
        self.ready = True
        self.closed = 0

    @property
    def window_ms(self) -> float:
        return WINDOW_MS if self.ready else 0.0

    @property
    def probabilities(self) -> list[float]:
        whole = self.fed // self._window - self._behind
        return [self._says(n) for n in range(whole)] if self.ready else []

    @property
    def failure(self) -> str:
        return self.broken

    def feed(self, pcm16: bytes) -> None:
        self.fed += len(pcm16)

    def close(self) -> None:
        self.closed += 1


class FakeDetector(SpeechDetector):
    """Opens :class:`FakeTrack` s; ``says(window) -> probability``."""

    def __init__(self, says: Callable[[int], float] = lambda _n: 0.9, behind: int = 0):
        self._says = says
        self._behind = behind
        self.tracks: list[FakeTrack] = []

    def listen(self, sample_rate: int) -> FakeTrack:
        self.tracks.append(FakeTrack(sample_rate, self._says, self._behind))
        return self.tracks[-1]
