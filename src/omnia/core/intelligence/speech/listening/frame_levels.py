"""Raw microphone audio as one loudness reading per short frame (pure, stdlib only).

An energy-based voice activity detector needs one number per frame: its RMS level. The frames
are :data:`FRAME_MS` long, the size speech detectors work in (WebRTC's uses 10, 20 or 30 ms):
long enough to average over a pitch period, short enough to place a start or an end to within
a syllable. The level is in dBFS (0 is full scale, a quiet room is around -60), because a
noise floor and a margin above it are additive in decibels whatever the microphone's gain.

No ``audioop`` (removed in Python 3.13, the interpreter the latest Anki bundles) and no numpy
(it cannot be vendored): samples are read with :mod:`array`, which decodes a frame in C.
"""

from __future__ import annotations

import math
from array import array

from omnia.core.intelligence.speech.audio.pcm_format import (
    FLOAT32,
    INT16,
    INT32,
    UINT8,
    PcmFormat,
)

#: The frame every reading covers.
FRAME_MS = 20
#: The reading of digital silence (an all-zero frame has no logarithm).
SILENCE_DB = -100.0
#: ``array`` type codes by encoding. ``i`` rather than ``l`` for 32-bit integers: ``l`` is
#: eight bytes on 64-bit Linux and macOS but four on Windows.
_TYPECODE = {UINT8: "B", INT16: "h", INT32: "i", FLOAT32: "f"}
#: What a full-scale sample is, by encoding (unsigned 8-bit is centred on 128).
_FULL_SCALE = {UINT8: 128.0, INT16: 32768.0, INT32: 2147483648.0, FLOAT32: 1.0}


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
        self._format = pcm
        self._frame_bytes = pcm.bytes_for(frame_ms)
        self._pending = bytearray()

    def feed(self, chunk: bytes) -> list[float]:
        """The level of every frame ``chunk`` completes, oldest first."""
        self._pending.extend(chunk)
        size = self._frame_bytes
        count = len(self._pending) // size
        levels = [
            self.level_db(bytes(self._pending[at * size : (at + 1) * size]))
            for at in range(count)
        ]
        del self._pending[: count * size]
        return levels

    def level_db(self, frame: bytes) -> float:
        """The RMS level of one frame of this stream, in dBFS (``SILENCE_DB`` at the least)."""
        encoding = self._format.encoding
        samples = array(_TYPECODE[encoding], frame)
        if not samples:
            return SILENCE_DB
        if encoding == UINT8:
            centred = [value - 128 for value in samples]
            energy = math.fsum(value * value for value in centred)
        else:
            energy = math.fsum(value * value for value in samples)
        rms = math.sqrt(energy / len(samples)) / _FULL_SCALE[encoding]
        if rms <= 0.0:
            return SILENCE_DB
        return max(SILENCE_DB, 20.0 * math.log10(rms))
