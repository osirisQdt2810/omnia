"""Raw microphone audio as one loudness reading per short frame (pure, stdlib only).

An energy-based voice activity detector needs one number per frame: its RMS level. The level
is in dBFS (0 is full scale, a quiet room is around -60), because a noise floor and a margin
above it are additive in decibels whatever the microphone's gain. The frames are cut by
:class:`~.frames.PcmFrames`.
"""

from __future__ import annotations

import math

from omnia.core.intelligence.speech.audio.pcm_format import UINT8, PcmFormat
from omnia.core.intelligence.speech.listening.features.frames import (
    FRAME_MS,
    PcmFrames,
)

#: The reading of digital silence (an all-zero frame has no logarithm).
SILENCE_DB = -100.0


class FrameLevels:
    """Cuts a stream of PCM chunks into frames and reads each frame's level in dBFS.

    Chunks arrive at whatever size the device delivers them; the remainder of one waits for
    the next, so every reading covers exactly one frame.

    Args:
        pcm: The stream's format.
        frame_ms: The frame each reading covers.
    """

    def __init__(self, pcm: PcmFormat, frame_ms: int = FRAME_MS) -> None:
        self.frame_ms = frame_ms
        self._frames = PcmFrames(pcm, frame_ms)

    def feed(self, chunk: bytes) -> list[float]:
        """The level of every frame ``chunk`` completes, oldest first."""
        return [self.level_db(frame) for frame in self._frames.feed(chunk)]

    def level_db(self, frame: bytes) -> float:
        """The RMS level of one frame of this stream, in dBFS (``SILENCE_DB`` at the least)."""
        samples = self._frames.samples(frame)
        if not samples:
            return SILENCE_DB
        if self._frames.pcm.encoding == UINT8:
            centred = [value - 128 for value in samples]
            energy = math.fsum(value * value for value in centred)
        else:
            energy = math.fsum(value * value for value in samples)
        rms = math.sqrt(energy / len(samples)) / self._frames.full_scale
        if rms <= 0.0:
            return SILENCE_DB
        return max(SILENCE_DB, 20.0 * math.log10(rms))
