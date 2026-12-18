"""Tests for the canned microphone: it is built exactly as Voice Answer builds the real one.

Voice Answer constructs ``MicRecorder`` and ``LiveMicInput`` on its plugin module, where the
shots swap in the canned pair. A constructor argument the real classes gain and the canned ones
lack stops the feature from starting, and every Voice Answer picture fails.
"""

from __future__ import annotations

import inspect

import pytest

from omnia.core.intelligence.speech.audio.live_input import LiveMicInput
from omnia.core.intelligence.speech.audio.recorder import MicRecorder
from scripts.dev.guide_shots.driver.fakes.audio import CannedLiveInput, CannedRecorder


@pytest.mark.parametrize(
    ("canned", "real"),
    [(CannedRecorder, MicRecorder), (CannedLiveInput, LiveMicInput)],
)
def test_the_canned_microphone_takes_the_real_ones_arguments(canned, real):
    real_names = list(inspect.signature(real.__init__).parameters)
    assert list(inspect.signature(canned.__init__).parameters) == real_names


def test_a_picked_microphone_is_accepted_and_nothing_is_opened():
    recorder = CannedRecorder(device=lambda: "Built-in Microphone")
    stream = CannedLiveInput(device=lambda: "Built-in Microphone")

    assert not recorder.recording
    assert not stream.active
