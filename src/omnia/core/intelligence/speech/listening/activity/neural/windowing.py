"""A listen's frames as the fixed windows a voice-activity model reads (pure).

Voice-activity models (Silero's, the one omnia-infer is to serve) read 16 kHz mono in fixed
windows: :data:`WINDOW_SAMPLES` samples (32 ms). Frames arrive at the device's own rate and in
20 ms; :class:`VadWindows` resamples each frame to :data:`MODEL_RATE` (linear interpolation,
enough for a model that only tells speech from not) and hands out every window it completes,
as 16-bit PCM bytes ready to send.
"""

from __future__ import annotations

from array import array
from collections.abc import Sequence

#: The rate the model reads, in Hz.
MODEL_RATE = 16000
#: The samples one window holds (32 ms at :data:`MODEL_RATE`).
WINDOW_SAMPLES = 512
_FULL = 32767


class VadWindows:
    """Collects frames' samples into whole model windows."""

    def __init__(self) -> None:
        self._pending: list[float] = []

    def feed(self, samples: Sequence[float], sample_rate: int) -> list[bytes]:
        """Every window ``samples`` (one channel, -1..1, at ``sample_rate``) completes, as
        16-bit PCM at :data:`MODEL_RATE`, oldest first."""
        self._pending.extend(self.resampled(samples, sample_rate))
        windows = []
        while len(self._pending) >= WINDOW_SAMPLES:
            window, self._pending = (
                self._pending[:WINDOW_SAMPLES],
                self._pending[WINDOW_SAMPLES:],
            )
            windows.append(
                array(
                    "h", (int(max(-1.0, min(1.0, value)) * _FULL) for value in window)
                ).tobytes()
            )
        return windows

    @staticmethod
    def resampled(samples: Sequence[float], sample_rate: int) -> list[float]:
        """``samples`` at :data:`MODEL_RATE`, by linear interpolation."""
        if sample_rate == MODEL_RATE or not samples:
            return list(samples)
        count = max(1, round(len(samples) * MODEL_RATE / sample_rate))
        step = (len(samples) - 1) / max(1, count - 1)
        out = []
        for at in range(count):
            position = at * step
            low = int(position)
            high = min(low + 1, len(samples) - 1)
            fraction = position - low
            out.append(samples[low] * (1 - fraction) + samples[high] * fraction)
        return out
