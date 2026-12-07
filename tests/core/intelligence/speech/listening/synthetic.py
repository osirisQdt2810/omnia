"""Synthetic microphone audio: tones and room noise at a chosen level, as raw PCM bytes."""

from __future__ import annotations

import math
import random
from array import array

from omnia.core.intelligence.speech.audio.pcm_format import PcmFormat

#: The format the tests speak in unless they say otherwise: what the live input asks for.
MONO_16K = PcmFormat(16000, 1)
_FULL = 32767


def tone(ms: int, db: float, *, pcm: PcmFormat = MONO_16K, hz: float = 220.0) -> bytes:
    """``ms`` of a sine whose RMS level is ``db`` dBFS (speech, as far as energy goes)."""
    peak = math.sqrt(2) * 10 ** (db / 20) * _FULL
    count = pcm.sample_rate * ms // 1000
    samples = array("h")
    for at in range(count):
        value = int(peak * math.sin(2 * math.pi * hz * at / pcm.sample_rate))
        samples.extend([value] * pcm.channels)
    return samples.tobytes()


def noise(ms: int, db: float, *, pcm: PcmFormat = MONO_16K, seed: int = 7) -> bytes:
    """``ms`` of uniform noise whose RMS level is about ``db`` dBFS (a room)."""
    # A uniform variable on [-a, a] has an RMS of a / sqrt(3).
    span = math.sqrt(3) * 10 ** (db / 20) * _FULL
    rng = random.Random(seed)
    count = pcm.sample_rate * ms // 1000 * pcm.channels
    return array("h", (int(rng.uniform(-span, span)) for _ in range(count))).tobytes()


def frames(*runs: tuple[int, float], frame_ms: int = 20) -> list[float]:
    """Levels frame by frame: ``frames((300, -60), (500, -20))`` is 15 quiet, 25 loud."""
    return [db for ms, db in runs for _ in range(ms // frame_ms)]
