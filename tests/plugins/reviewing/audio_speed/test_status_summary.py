"""Audio Speed's line on the settings overview (``AudioSpeedPlugin.status_summary``)."""

from __future__ import annotations

from omnia.core.language.i18n import tr
from omnia.plugins.reviewing.audio_speed import AudioSpeedPlugin


class TestTheLine:
    def test_it_says_both_sides_speeds(self):
        line = AudioSpeedPlugin().status_summary({"rate": 1.25})

        assert tr(line) == "Front 1.25×, back 1×"
