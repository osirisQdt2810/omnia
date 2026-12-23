"""16-bit mono samples brought down to a lower rate (:class:`Resampler`, pure).

Anki's own recorder on a Mac writes 44.1 kHz, while every speech model hears 16 kHz and its
server resamples the upload first: sending 44.1 kHz only sends 2.76 times the bytes. A windowed
sinc low-pass (Blackman window, cut off just under the new rate's Nyquist frequency) keeps what a
speech model hears and drops what it would throw away. Polyphase: one set of taps per fractional
position, made once per pair of rates.

Pure: stdlib only, no ``aqt``/``anki`` import.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from functools import lru_cache
from operator import mul

#: The low-pass cut-off, as a share of the new rate's Nyquist frequency.
CUTOFF = 0.9
#: Zero crossings of the sinc on each side of a tap set: more taps, a steeper filter.
ZERO_CROSSINGS = 4


class Resampler:
    """Brings 16-bit samples from ``source`` Hz down to ``target`` Hz.

    Args:
        source: The samples' rate.
        target: The rate wanted; at most ``source`` (raising a rate sends more bytes, never
            fewer, and a server does it better).

    Raises:
        ValueError: A rate that is not positive, or a target above the source.
    """

    def __init__(self, source: int, target: int) -> None:
        if source <= 0 or target <= 0:
            raise ValueError("sample rates must be positive")
        if target > source:
            raise ValueError("the resampler only lowers a rate")
        divisor = math.gcd(source, target)
        self.source, self.target = source, target
        self._up, self._down = target // divisor, source // divisor
        self._half, self._phases = _taps(self._up, self._down)

    def resample(self, samples: Sequence[int]) -> list[int]:
        """``samples`` at the target rate, rounded and held to 16 bits."""
        if self._up == self._down:
            return list(samples)
        half, phases, up, down = self._half, self._phases, self._up, self._down
        padded = [0] * half + list(samples) + [0] * half
        count = len(samples) * up // down
        out = []
        for index in range(count):
            position = index * down
            centre, phase = divmod(position, up)
            # Input samples centre-half+1 .. centre+half, shifted by the left padding.
            value = sum(
                map(mul, padded[centre + 1 : centre + 2 * half + 1], phases[phase])
            )
            rounded = int(value + 0.5) if value >= 0 else -int(-value + 0.5)
            out.append(
                32767 if rounded > 32767 else -32768 if rounded < -32768 else rounded
            )
        return out


@lru_cache(maxsize=8)
def _taps(up: int, down: int) -> tuple[int, tuple[tuple[float, ...], ...]]:
    """``(half, phases)``: how many input samples each side of an output a tap set spans, and
    one tap set per fractional position ``phase / up``, each summing to one."""
    if up == down:
        return 0, ()
    # The cut-off in cycles per input sample, under the new rate's Nyquist frequency.
    cutoff = 0.5 * (up / down) * CUTOFF
    half = math.ceil(ZERO_CROSSINGS / (2 * cutoff))
    phases = []
    for phase in range(up):
        fraction = phase / up
        taps = []
        for offset in range(-half + 1, half + 1):
            distance = offset - fraction
            taps.append(_sinc(2 * cutoff * distance) * _blackman(distance / half))
        total = sum(taps)
        phases.append(tuple(tap / total for tap in taps))
    return half, tuple(phases)


def _sinc(x: float) -> float:
    return 1.0 if x == 0 else math.sin(math.pi * x) / (math.pi * x)


def _blackman(x: float) -> float:
    """The Blackman window at ``x`` in -1..1 (zero outside)."""
    if abs(x) >= 1:
        return 0.0
    angle = math.pi * (x + 1)
    return 0.42 - 0.5 * math.cos(angle) + 0.08 * math.cos(2 * angle)
