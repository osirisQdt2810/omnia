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


def voice(ms: int, db: float, *, pcm: PcmFormat = MONO_16K, f0: float = 150.0) -> bytes:
    """``ms`` of a voiced sound at about ``db`` dBFS RMS: harmonics of ``f0`` up to 3.4 kHz,
    strongest near a 700 Hz formant, rising and falling four times a second like syllables.
    """
    rate = pcm.sample_rate
    count = rate * ms // 1000
    harmonics = [
        (k * f0, 1.0 / (1.0 + abs(k * f0 - 700.0) / 400.0))
        for k in range(1, int(3400 // f0) + 1)
    ]
    raw = []
    for at in range(count):
        t = at / rate
        envelope = 0.65 + 0.35 * math.sin(2 * math.pi * 4 * t)
        raw.append(
            envelope
            * sum(
                a * math.sin(2 * math.pi * hz * t + k)
                for k, (hz, a) in enumerate(harmonics)
            )
        )
    rms = math.sqrt(sum(v * v for v in raw) / max(1, len(raw))) or 1.0
    scale = 10 ** (db / 20) / rms
    values: list[float] = []
    for value in raw:
        values.extend([value * scale] * pcm.channels)
    return _encode(values, pcm)


def hum(ms: int, db: float, *, pcm: PcmFormat = MONO_16K, hz: float = 50.0) -> bytes:
    """``ms`` of mains hum at about ``db`` dBFS RMS: ``hz`` and its next two harmonics."""
    rate = pcm.sample_rate
    count = rate * ms // 1000
    # RMS of a + b/2 + c/4 sines of unit peak: sqrt((1 + 1/4 + 1/16) / 2).
    peak = 10 ** (db / 20) / math.sqrt((1 + 0.25 + 0.0625) / 2)
    values: list[float] = []
    for at in range(count):
        t = at / rate
        value = peak * (
            math.sin(2 * math.pi * hz * t)
            + 0.5 * math.sin(2 * math.pi * 2 * hz * t)
            + 0.25 * math.sin(2 * math.pi * 3 * hz * t)
        )
        values.extend([value] * pcm.channels)
    return _encode(values, pcm)


def fan(ms: int, db: float, *, pcm: PcmFormat = MONO_16K, seed: int = 3) -> bytes:
    """``ms`` of a small fan at about ``db`` dBFS RMS: broadband noise with a low rumble, its
    level steady (white noise plus the same noise low-passed)."""
    rng = random.Random(seed)
    count = pcm.sample_rate * ms // 1000
    raw, rumble = [], 0.0
    for _ in range(count):
        white = rng.gauss(0.0, 1.0)
        rumble = 0.8 * rumble + 0.2 * white
        raw.append(white + rumble)
    rms = math.sqrt(sum(v * v for v in raw) / max(1, len(raw))) or 1.0
    scale = 10 ** (db / 20) / rms
    values: list[float] = []
    for value in raw:
        values.extend([value * scale] * pcm.channels)
    return _encode(values, pcm)


def mixed(*parts: tuple[int, bytes], pcm: PcmFormat = MONO_16K) -> bytes:
    """Sounds played together: each ``(start_ms, audio)`` added in from ``start_ms`` (16-bit)."""
    decoded = [(start, array("h", audio)) for start, audio in parts]
    length = max(
        pcm.sample_rate * start // 1000 * pcm.channels + len(samples)
        for start, samples in decoded
    )
    total = [0] * length
    for start, samples in decoded:
        offset = pcm.sample_rate * start // 1000 * pcm.channels
        for at, value in enumerate(samples):
            total[offset + at] += value
    return array("h", (max(-_FULL, min(_FULL, v)) for v in total)).tobytes()


def syllables(count: int, *, on_ms: int, gap_ms: int, db: float) -> bytes:
    """``count`` voiced syllables of ``on_ms`` with ``gap_ms`` of exact digital silence between
    them: a headset whose noise gate shuts between syllables."""
    beat = voice(on_ms, db) + silence(gap_ms)
    return beat * count
