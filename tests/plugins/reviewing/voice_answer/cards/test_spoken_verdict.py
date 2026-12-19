"""``cards/spoken_verdict``: what one card reads of the spoken verdict's settings."""

from __future__ import annotations

from types import SimpleNamespace

from omnia.plugins.reviewing.voice_answer.cards.spoken_verdict import (
    SpokenVerdictSetup,
)
from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings


class TestTheSetup:
    def test_defaults_are_off_one_second_and_quiet_when_correct(self):
        assert SpokenVerdictSetup.of(SimpleNamespace()) == SpokenVerdictSetup(
            False, 1.0, False
        )

    def test_a_pause_out_of_range_is_clamped(self):
        assert (
            SpokenVerdictSetup.of(SimpleNamespace(verdict_pause_seconds=9)).pause_s
            == 3.0
        )

    def test_the_settings_model_carries_them_with_their_defaults(self):
        setup = SpokenVerdictSetup.of(VoiceAnswerSettings())
        assert setup == SpokenVerdictSetup(say=False, pause_s=1.0, when_correct=False)
