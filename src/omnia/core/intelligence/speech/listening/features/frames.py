"""Raw microphone audio cut into short frames, each frame's samples decoded (pure, stdlib only).

Every stage after capture reads the stream one frame at a time. The frames are
:data:`FRAME_MS` long, the size speech detectors work in (WebRTC's uses 10, 20 or 30 ms): long
enough to average over a pitch period, short enough to place a start or an end to within a
syllable. Chunks arrive at whatever size the device delivers them; the remainder of one waits
for the next, so every frame is whole.

No ``audioop`` (removed in Python 3.13, the interpreter the latest Anki bundles) and no numpy
(it cannot be vendored): samples are read with :mod:`array`, which decodes a frame in C.
"""

from __future__ import annotations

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
#: ``array`` type codes by encoding. ``i`` rather than ``l`` for 32-bit integers: ``l`` is
#: eight bytes on 64-bit Linux and macOS but four on Windows.
_TYPECODE = {UINT8: "B", INT16: "h", INT32: "i", FLOAT32: "f"}
#: What a full-scale sample is, by encoding (unsigned 8-bit is centred on 128).
_FULL_SCALE = {UINT8: 128.0, INT16: 32768.0, INT32: 2147483648.0, FLOAT32: 1.0}


class PcmFrames:
    """Cuts a stream of PCM chunks into whole frames and decodes a frame's samples.

    Args:
        pcm: The stream's format.
        frame_ms: How long each frame is.
    """

    def __init__(self, pcm: PcmFormat, frame_ms: int = FRAME_MS) -> None:
        self.pcm = pcm
        self.frame_ms = frame_ms
        self._frame_bytes = pcm.bytes_for(frame_ms)
        self._pending = bytearray()

    @property
    def full_scale(self) -> float:
        """The magnitude of a full-scale sample in this stream's encoding."""
        return _FULL_SCALE[self.pcm.encoding]

    def feed(self, chunk: bytes) -> list[bytes]:
        """Every frame ``chunk`` completes, oldest first."""
        self._pending.extend(chunk)
        size = self._frame_bytes
        count = len(self._pending) // size
        frames = [
            bytes(self._pending[at * size : (at + 1) * size]) for at in range(count)
        ]
        del self._pending[: count * size]
        return frames

    def samples(self, frame: bytes) -> array:  # type: ignore[type-arg]
        """``frame``'s samples as stored (interleaved channels, unsigned 8-bit not centred)."""
        return array(_TYPECODE[self.pcm.encoding], frame)

    def mono(self, frame: bytes) -> list[float]:
        """``frame`` as one channel of floats in -1..1 (the channels averaged)."""
        samples = self.samples(frame)
        offset = 128.0 if self.pcm.encoding == UINT8 else 0.0
        scale = self.full_scale
        channels = max(1, self.pcm.channels)
        if channels == 1:
            return [(value - offset) / scale for value in samples]
        width = channels * scale
        return [
            (sum(samples[at : at + channels]) - offset * channels) / width
            for at in range(0, len(samples) - channels + 1, channels)
        ]
