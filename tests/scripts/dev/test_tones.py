"""The tones that tell right and wrong: short, soft, one high and one low, and the shipped files
are what the script makes."""

from __future__ import annotations

import itertools
import wave
from array import array
from pathlib import Path

import pytest

from scripts.dev.tones import ToneMaker


def _read(path: Path) -> tuple[array[int], int]:
    with wave.open(str(path)) as audio:
        samples = array("h")
        samples.frombytes(audio.readframes(audio.getnframes()))
        return samples, audio.getframerate()


def _crossings(samples: array[int]) -> int:
    """How often the sound rises through zero: how high it is."""
    return sum(a < 0 <= b for a, b in itertools.pairwise(samples))


class TestTheTones:
    @pytest.mark.parametrize("name", ToneMaker.NOTES)
    def test_each_is_short_soft_and_starts_and_ends_silent(self, name):
        samples, rate = _read(ToneMaker.TARGET / name)

        assert len(samples) / rate == pytest.approx(0.3)
        assert 0.15 < max(map(abs, samples)) / 32767 <= ToneMaker.PEAK
        assert abs(samples[0]) < 50 and abs(samples[-1]) < 50

    def test_right_is_higher_than_wrong(self):
        right, _rate = _read(ToneMaker.TARGET / "correct-tone.wav")
        wrong, _rate = _read(ToneMaker.TARGET / "incorrect-tone.wav")

        assert _crossings(right) > 2 * _crossings(wrong)

    def test_the_shipped_files_are_what_the_script_makes(self, tmp_path):
        for made in ToneMaker().write(tmp_path):
            ours, _rate = _read(made)
            shipped, _rate = _read(ToneMaker.TARGET / made.name)

            assert len(ours) == len(shipped)
            # A rounding apart at most: the sine is the platform's.
            assert max(abs(a - b) for a, b in zip(ours, shipped, strict=True)) <= 1
