"""The shape of one frame's spectrum: how voice-like its sound is (pure, stdlib only).

Two numbers per frame tell a voice from a steady hiss without a model:

* **Voice-band ratio**: of the frame's energy from :data:`VOICE_LOW_HZ` up (to 8000 Hz), the
  share below :data:`VOICE_HIGH_HZ`: the band a telephone carries because speech lives there.
  White hiss spreads evenly (a ratio near 0.4); a vowel sits almost wholly inside. What lies
  below the band (a low voice's own pitch, mains hum, rumble) counts on neither side, so a deep
  voice is not taken for noise.
* **Spectral flatness**: the geometric over the arithmetic mean of the band powers. A voice is
  a row of harmonics, peaks and gaps (low flatness); hiss is the same everywhere (near 0.6 for
  one short frame of white noise, whose band powers scatter).

Measured with a small DFT, not an FFT: only :data:`_BIN_COUNT` bins, :data:`_STEP_HZ` apart,
each a dot product of the frame with a Hann-windowed cosine and sine computed once. The frame is
first averaged down to about :data:`_TARGET_RATE` (a 48 kHz device: three samples to one), so a
20 ms frame costs a few thousand multiplications done in C by ``sum(map(mul, …))``, cheap enough
for the listening thread at fifty frames a second.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from operator import mul

from omnia.core.intelligence.speech.listening.features.frames import FRAME_MS

#: The band speech lives in (a telephone's), in Hz.
VOICE_LOW_HZ = 300.0
VOICE_HIGH_HZ = 3400.0
#: The bins: every :data:`_STEP_HZ` from :data:`_FIRST_HZ` up to :data:`_TOP_HZ` (or the
#: stream's Nyquist frequency, if lower).
_FIRST_HZ = 100.0
_STEP_HZ = 200.0
_TOP_HZ = 8000.0
_BIN_COUNT = int((_TOP_HZ - _FIRST_HZ) // _STEP_HZ)
#: The rate a frame is averaged down to before it is measured (never below it).
_TARGET_RATE = 16000
#: Keeps an empty band's logarithm finite.
_EPSILON = 1e-20


@dataclass(frozen=True)
class SpectralShape:
    """How voice-like one frame's spectrum is.

    Attributes:
        voice_ratio: The share of its energy above :data:`VOICE_LOW_HZ` that lies in the
            voice band, 0..1.
        flatness: Its spectral flatness, 0 (a pure tone) .. 1 (perfectly even).
    """

    voice_ratio: float
    flatness: float


#: What a frame with no energy at all reads as: nothing voice-like in it.
SILENT_SHAPE = SpectralShape(voice_ratio=0.0, flatness=1.0)


class Spectrum:
    """Reads the :class:`SpectralShape` of frames of one stream.

    Args:
        sample_rate: The stream's rate, in Hz.
        frame_ms: How long each frame is.
    """

    def __init__(self, sample_rate: int, frame_ms: int = FRAME_MS) -> None:
        self._factor = max(1, int(sample_rate) // _TARGET_RATE)
        rate = sample_rate / self._factor
        self._length = max(1, round(rate * frame_ms / 1000))
        top = min(_TOP_HZ, rate / 2)
        hertz = [_FIRST_HZ + _STEP_HZ * at for at in range(_BIN_COUNT)]
        self._hertz = [hz for hz in hertz if hz < top]
        length = self._length
        window = [
            0.5 - 0.5 * math.cos(2 * math.pi * at / max(1, length - 1))
            for at in range(length)
        ]
        self._rows = [
            (
                [
                    w * math.cos(2 * math.pi * hz * at / rate)
                    for at, w in enumerate(window)
                ],
                [
                    w * math.sin(2 * math.pi * hz * at / rate)
                    for at, w in enumerate(window)
                ],
            )
            for hz in self._hertz
        ]
        self._voice = [VOICE_LOW_HZ <= hz <= VOICE_HIGH_HZ for hz in self._hertz]
        self._above = [hz >= VOICE_LOW_HZ for hz in self._hertz]

    def shape(self, mono: Sequence[float]) -> SpectralShape:
        """The shape of one frame, given as one channel of floats (-1..1)."""
        samples = self._decimated(mono)
        if not samples or not self._rows:
            return SILENT_SHAPE
        mean = math.fsum(samples) / len(samples)
        centred = [value - mean for value in samples]
        powers = [
            sum(map(mul, centred, cos)) ** 2 + sum(map(mul, centred, sin)) ** 2
            for cos, sin in self._rows
        ]
        total = math.fsum(powers)
        if total <= _EPSILON:
            return SILENT_SHAPE
        voice = math.fsum(
            p for p, keep in zip(powers, self._voice, strict=True) if keep
        )
        above = math.fsum(
            p for p, keep in zip(powers, self._above, strict=True) if keep
        )
        log_mean = math.fsum(math.log(p + _EPSILON) for p in powers) / len(powers)
        flatness = math.exp(log_mean) / (total / len(powers))
        ratio = voice / above if above > _EPSILON else 0.0
        return SpectralShape(voice_ratio=ratio, flatness=min(1.0, flatness))

    def _decimated(self, mono: Sequence[float]) -> list[float]:
        """``mono`` averaged down by the stream's factor, cut or padded to one frame."""
        factor = self._factor
        if factor == 1:
            samples = list(mono)
        else:
            samples = [
                math.fsum(mono[at : at + factor]) / factor
                for at in range(0, len(mono) - factor + 1, factor)
            ]
        if len(samples) >= self._length:
            return samples[: self._length]
        return samples + [0.0] * (self._length - len(samples))
