"""A live stream's chunks as 16-bit mono PCM, at the device's own rate (pure, stdlib only).

A microphone opens in its own format (:class:`~.pcm_format.PcmFormat`: often 48 kHz, stereo,
float or 16-bit); live speech-to-text takes 16-bit little-endian mono, at a rate it is told
(ADR-120: the server resamples). :class:`Downmix` turns each chunk into that, averaging the
channels, and keeps a chunk's trailing partial frame for the next one, so a chunk boundary
inside a frame never shifts the audio. Built on :mod:`array`, never ``audioop`` (removed in
Python 3.13).
"""

from __future__ import annotations

import sys
from array import array
from collections.abc import Sequence

from omnia.core.intelligence.speech.audio.pcm_format import (
    FLOAT32,
    INT16,
    INT32,
    UINT8,
    PcmFormat,
)

#: Each encoding's :mod:`array` type code, and the scale that maps it onto 16 bits.
_CODES = {INT16: ("h", 1.0), INT32: ("i", 1 / 65536), FLOAT32: ("f", 32767.0)}


class Downmix:
    """Turns one stream's chunks into 16-bit little-endian mono (see the module docstring).

    Args:
        pcm: The stream's format.
    """

    def __init__(self, pcm: PcmFormat) -> None:
        self.pcm = pcm
        self._rest = b""

    @property
    def sample_rate(self) -> int:
        """The rate of what :meth:`feed` gives back: the device's own."""
        return self.pcm.sample_rate

    def feed(self, chunk: bytes) -> bytes:
        """``chunk`` (and what was left of the last one) as 16-bit mono, whole frames only."""
        data = self._rest + chunk
        whole = len(data) // self.pcm.bytes_per_frame * self.pcm.bytes_per_frame
        self._rest = data[whole:]
        if not whole:
            return b""
        samples: Sequence[float] = self._samples(data[:whole])
        channels = self.pcm.channels
        if channels > 1:
            samples = [
                sum(samples[i : i + channels]) / channels
                for i in range(0, len(samples), channels)
            ]
        out = array("h", (max(-32768, min(32767, int(value))) for value in samples))
        if sys.byteorder == "big":
            out.byteswap()
        return out.tobytes()

    def _samples(self, data: bytes) -> Sequence[float]:
        """Every sample of ``data`` on the 16-bit scale, channels still interleaved."""
        if self.pcm.encoding == UINT8:
            return [(byte - 128) * 256.0 for byte in data]
        code, scale = _CODES[self.pcm.encoding]
        values = array(code)
        values.frombytes(data)  # native-endian, as the device delivers it
        if code == "h" and self.pcm.channels == 1:
            return values.tolist()
        return [value * scale for value in values]
