"""Frames at any rate become the model's 512-sample windows at 16 kHz."""

from __future__ import annotations

from omnia.core.intelligence.speech.listening.activity.neural import (
    MODEL_RATE,
    WINDOW_SAMPLES,
    VadWindows,
)


class TestWindows:
    def test_whole_windows_of_sixteen_bit_pcm(self):
        windows = VadWindows()

        out = windows.feed([0.5] * 1100, MODEL_RATE)

        assert [len(window) for window in out] == [WINDOW_SAMPLES * 2] * 2

    def test_a_device_rate_is_resampled(self):
        assert len(VadWindows.resampled([0.0] * 960, 48000)) == 320
