"""``Resampler``: a lower rate, the band a speech model hears kept, what is above it dropped."""

from __future__ import annotations

import math

import pytest

from omnia.core.intelligence.providers.stt.upload.resampler import Resampler


def _tone(hz: float, rate: int, seconds: float, amplitude: int = 10000) -> list[int]:
    return [
        int(amplitude * math.sin(2 * math.pi * hz * i / rate))
        for i in range(int(rate * seconds))
    ]


def _rms(samples: list[int]) -> float:
    middle = samples[len(samples) // 4 : 3 * len(samples) // 4]
    return math.sqrt(sum(s * s for s in middle) / len(middle))


class TestResampler:
    @pytest.mark.parametrize("source", [44100, 48000, 22050])
    def test_the_length_follows_the_rates(self, source):
        out = Resampler(source, 16000).resample([0] * source)

        assert len(out) == 16000

    def test_a_tone_in_the_speech_band_keeps_its_level(self):
        out = Resampler(44100, 16000).resample(_tone(1000, 44100, 0.5))

        assert _rms(out) == pytest.approx(10000 / math.sqrt(2), rel=0.03)

    def test_a_tone_above_the_new_nyquist_is_dropped_not_folded_back(self):
        out = Resampler(44100, 16000).resample(_tone(12000, 44100, 0.5))

        assert _rms(out) < 0.03 * 10000

    def test_a_constant_stays_constant_and_full_scale_stays_in_16_bits(self):
        out = Resampler(48000, 16000).resample([32767] * 4800)

        assert all(value == 32767 for value in out[50:-50])
        assert max(out) <= 32767 and min(out) >= -32768

    def test_the_same_rate_is_a_copy(self):
        assert Resampler(16000, 16000).resample([1, 2, 3]) == [1, 2, 3]

    @pytest.mark.parametrize("source,target", [(8000, 16000), (0, 16000), (16000, -1)])
    def test_it_only_lowers_a_positive_rate(self, source, target):
        with pytest.raises(ValueError):
            Resampler(source, target)
