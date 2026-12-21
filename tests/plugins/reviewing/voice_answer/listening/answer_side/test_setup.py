"""How a card listens for "done": its scope's ``done_*`` settings, and the hint it sends."""

from __future__ import annotations

import pytest

from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.listening.answer_side import DoneSetup
from omnia.plugins.reviewing.voice_answer.listening.answer_side.setup import (
    REARM_MS,
    TAKE_MS,
)
from tests.plugins.reviewing.voice_answer.voice_fakes import (
    CARD_1,
    FakeCard,
    scoped,
    scoped_section,
)


class TestTheSettings:
    def test_off_by_default(self):
        assert DoneSetup.of(VoiceAnswerSettings()).enabled is False

    def test_on_and_auto_with_its_own_timings(self):
        setup = DoneSetup.of(
            VoiceAnswerSettings(
                done_enabled=True,
                done_listen_after_seconds=0.5,
                done_end_silence_seconds=0.6,
                done_sensitivity="high",
                done_idle_minutes=2,
                # The question's own timings are not read.
                end_silence_seconds=2.5,
            )
        )

        assert (setup.enabled, setup.hands_free, setup.settle_ms) == (True, True, 500)
        assert setup.idle_ms == 120_000
        timing = setup.endpointing
        assert (timing.end_silence_ms, timing.sensitivity) == (600, "high")
        # A take is 3 s at most, and a listen that hears nothing starts again: not settings.
        assert (timing.max_speech_ms, timing.start_timeout_ms) == (TAKE_MS, REARM_MS)
        assert TAKE_MS == 3000

    def test_it_pauses_after_five_minutes_of_no_speech_by_default(self):
        assert DoneSetup.of(VoiceAnswerSettings()).idle_ms == 300_000

    def test_manual_is_pressed(self):
        setup = DoneSetup.of(VoiceAnswerSettings(done_enabled=True, done_mode="manual"))

        assert setup.hands_free is False

    def test_a_card_not_answered_by_voice_does_not_listen(self):
        setup = DoneSetup.of(
            VoiceAnswerSettings(done_enabled=True, answer_by_voice=False)
        )

        assert setup.enabled is False


class TestTheHint:
    @pytest.mark.parametrize("strength", ["light", "sound_alikes", "full"])
    def test_done_is_named_while_hint_strength_prompts(self, strength):
        setup = DoneSetup.of(VoiceAnswerSettings(hint_strength=strength))

        assert setup.biased and setup.hint.prompt().text == "done."

    @pytest.mark.parametrize("strength", ["off", "acoustic"])
    def test_nothing_is_sent_while_it_does_not(self, strength):
        setup = DoneSetup.of(VoiceAnswerSettings(hint_strength=strength))

        assert setup.biased is False and setup.hint.prompt().text == ""

    def test_next_is_named_once_the_tries_ran_out(self):
        setup = DoneSetup.of(VoiceAnswerSettings(hint_strength="full")).saying("next")

        assert setup.hint.prompt().text == "next."
        assert setup.prompt("Space")[0] == "Say “next”…"
        assert setup.outcome("Next!", "Next!").move_on
        assert not setup.outcome("done", "done").move_on

    def test_the_former_switch_still_reads(self):
        assert DoneSetup.of(VoiceAnswerSettings(bias_recognition=False)).biased is False


class TestScopes:
    def test_a_note_type_and_a_card_have_their_own(self):
        settings = scoped(
            scoped_section(
                note_type={"done_enabled": True, "done_mode": "manual"},
                cards={CARD_1: {"done_mode": "auto", "hint_strength": "off"}},
            )
        )

        card = DoneSetup.of(settings.for_card(FakeCard()))
        other = DoneSetup.of(settings.for_card(FakeCard(template="Card 2")))
        elsewhere = DoneSetup.of(settings.for_card(FakeCard(note_type_id=99)))

        assert (card.enabled, card.hands_free, card.biased) == (True, True, False)
        assert (other.enabled, other.hands_free, other.biased) == (True, False, True)
        assert elsewhere.enabled is False
