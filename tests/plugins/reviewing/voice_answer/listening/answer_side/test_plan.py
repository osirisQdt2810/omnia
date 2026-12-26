"""``listening/answer_side/plan``: what the back does after the first answer's verdict."""

from __future__ import annotations

import pytest

from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.feedback.verdict import (
    CORRECT,
    INCORRECT,
    NO_ANSWER,
)
from omnia.plugins.reviewing.voice_answer.listening.answer_side.plan import (
    DONE,
    MOVE_ON,
    SAY_AGAIN,
    WAIT,
    BackPlan,
)


def _plan(**values) -> BackPlan:
    return BackPlan.of(VoiceAnswerSettings(**values))


class TestTheAction:
    def test_right_moves_on_while_its_switch_is_on(self):
        assert _plan(move_on_when_right=True).action(CORRECT) == MOVE_ON

    def test_wrong_is_said_again_while_its_switch_is_on(self):
        assert _plan(say_again_when_wrong=True).action(INCORRECT) == SAY_AGAIN

    @pytest.mark.parametrize("verdict", [CORRECT, NO_ANSWER, None])
    def test_right_or_nothing_said_goes_straight_to_the_next_step(self, verdict):
        assert (
            _plan(say_again_when_wrong=True, done_enabled=True).action(verdict) == DONE
        )
        assert _plan(say_again_when_wrong=True).action(verdict) == WAIT

    def test_a_switch_on_never_accepts_done(self):
        plan = _plan(
            move_on_when_right=True, say_again_when_wrong=True, done_enabled=True
        )

        assert (plan.action(CORRECT), plan.action(INCORRECT)) == (MOVE_ON, SAY_AGAIN)

    def test_a_switch_off_accepts_done_only_with_its_own_switch(self):
        assert _plan(done_enabled=True).action(CORRECT) == DONE
        assert (
            _plan(done_enabled=True, move_on_when_right=True).action(INCORRECT) == DONE
        )
        assert _plan().action(INCORRECT) == WAIT

    def test_a_card_not_answered_by_voice_has_done_only(self):
        plan = _plan(move_on_when_right=True, say_again_when_wrong=True)

        assert plan.action(None) == WAIT
        assert _plan(done_enabled=True, say_again_when_wrong=True).action(None) == DONE


class TestTheTries:
    def test_three_by_default_and_zero_is_no_limit(self):
        assert _plan().tries == 3
        assert _plan(say_again_tries=0).tries == 0


class TestWatchingTheBack:
    def test_any_switch_that_acts_by_itself_follows_the_backs_audio(self):
        assert _plan(move_on_when_right=True).watches_back
        assert _plan(say_again_when_wrong=True).watches_back
        assert _plan(done_enabled=True).watches_back

    def test_manual_done_alone_does_not(self):
        assert not _plan(done_enabled=True, done_mode="manual").watches_back
        assert not _plan().watches_back

    def test_speaking_aloud_with_the_items_follows_its_own_clips_in_manual_too(self):
        manual = {"done_enabled": True, "done_mode": "manual", "done_aloud": True}

        assert _plan(**manual, done_aloud_ask=True).watches_back
        assert _plan(**manual, done_aloud_result=True).watches_back
        # The parent alone says nothing, so nothing is followed.
        assert not _plan(**manual).watches_back


class TestListeningWhileSomethingPlays:
    """The tick box "while the audio plays" of saying it again (TODO 77), and "Speak as soon as ✓ or
    ✗ shows" (ADR-156)."""

    def test_only_saying_it_again_listens_over_the_cards_audio(self):
        plan = _plan(say_again_when_wrong=True, done_enabled=True)

        assert [plan.overlap(does) for does in (SAY_AGAIN, DONE, MOVE_ON, WAIT)] == [
            True,
            False,
            False,
            False,
        ]

    def test_as_its_box_says(self):
        assert not _plan(say_again_overlap=False).overlap(SAY_AGAIN)

    def test_a_stored_box_of_the_word_that_moves_on_is_ignored(self):
        assert not _plan(done_enabled=True, done_overlap=True).overlap(DONE)

    @pytest.mark.parametrize("box", [True, False])
    @pytest.mark.parametrize("at_once", [True, False])
    @pytest.mark.parametrize(
        ("on", "wants"),
        [
            ({}, lambda box, at_once: False),
            ({"say_again_when_wrong": True}, lambda box, at_once: box or at_once),
            ({"done_enabled": True}, lambda box, at_once: at_once),
        ],
    )
    def test_the_devices_are_read_only_when_one_would_act(
        self, on, wants, at_once, box
    ):
        plan = _plan(**on, say_again_overlap=box, speak_at_once=at_once)

        assert plan.wants_private_output is wants(box, at_once)


class TestHowATryIsTold:
    def test_a_voice_and_the_microphone_at_once_by_default(self):
        assert (_plan().tones, _plan().at_once) == (False, True)

    def test_a_tone_when_asked_and_a_newer_builds_way_reads_as_a_voice(self):
        assert _plan(retry_told_by="tone").tones
        assert not _plan(retry_told_by="bells").tones
