"""Synthetic microphone audio: tones and room noise at a chosen level, as raw PCM bytes."""

from __future__ import annotations

import math
import random
from array import array

from omnia.core.intelligence.speech.audio.pcm_format import FLOAT32, PcmFormat

#: The format the tests speak in unless they say otherwise: what the live input asks for.
MONO_16K = PcmFormat(16000, 1)
_FULL = 32767


#: A device's own format on a Mac: 48 kHz stereo float (what the live input now opens).
STEREO_48K_FLOAT = PcmFormat(48000, 2, FLOAT32)


def _encode(values: list[float], pcm: PcmFormat) -> bytes:
    """Full-scale-relative sample values (-1..1) as ``pcm``'s bytes (16-bit or float)."""
    if pcm.encoding == FLOAT32:
        return array("f", values).tobytes()
    return array("h", (int(value * _FULL) for value in values)).tobytes()


def tone(ms: int, db: float, *, pcm: PcmFormat = MONO_16K, hz: float = 220.0) -> bytes:
    """``ms`` of a sine whose RMS level is ``db`` dBFS (speech, as far as energy goes)."""
    peak = math.sqrt(2) * 10 ** (db / 20)
    count = pcm.sample_rate * ms // 1000
    values: list[float] = []
    for at in range(count):
        value = peak * math.sin(2 * math.pi * hz * at / pcm.sample_rate)
        values.extend([value] * pcm.channels)
    return _encode(values, pcm)


def noise(ms: int, db: float, *, pcm: PcmFormat = MONO_16K, seed: int = 7) -> bytes:
    """``ms`` of uniform noise whose RMS level is about ``db`` dBFS (a room)."""
    # A uniform variable on [-a, a] has an RMS of a / sqrt(3).
    span = math.sqrt(3) * 10 ** (db / 20)
    rng = random.Random(seed)
    count = pcm.sample_rate * ms // 1000 * pcm.channels
    return _encode([rng.uniform(-span, span) for _ in range(count)], pcm)


def silence(ms: int, *, pcm: PcmFormat = MONO_16K) -> bytes:
    """``ms`` of exact digital silence (all-zero samples): a dead stream, not a quiet room."""
    return bytes(pcm.bytes_for(ms))


def frames(*runs: tuple[int, float], frame_ms: int = 20) -> list[float]:
    """Levels frame by frame: ``frames((300, -60), (500, -20))`` is 15 quiet, 25 loud."""
    return [db for ms, db in runs for _ in range(ms // frame_ms)]
