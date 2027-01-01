"""Voice Answer on a card asked in steps, beside Auto Flip: each step is listened to, judged, said
again and moved on from as a card is, and whichever is done first turns the step.

Both real plugins on the fake reviewer of ``test_hands_free_review``; the steps are a fake asker.
"""

from __future__ import annotations

import pytest

from omnia.core.components.config.note_types import CardSwitch
from omnia.core.intelligence.speech.listening.turn import (
    NO_SPEECH,
    SPEECH_STARTED,
    TURN_ENDED,
)
from omnia.core.reviewer.ease_pipeline import GradeSource
from omnia.core.reviewer.side import ANSWER, QUESTION
from omnia.core.reviewer.voice_input import Expectation
from omnia.core.system import anki_compat
from omnia.plugins.reviewing.voice_answer.listening.input_fields import (
    LISTEN_AGAIN_TIMES,
)
from omnia.plugins.reviewing.voice_answer.listening.moving_on.listener import (
    MEDIA_GRACE_MS,
)
from tests.core.reviewer.test_side import FakeSteps
from tests.plugins.reviewing.voice_answer.test_hands_free_review import (
    ANSWER_DELAY_MS,
    _clip_plays,
    played,
    review,
)
from tests.plugins.reviewing.voice_answer.voice_fakes import SETTLE_MS

__all__ = ["played", "review"]


class _Asked:
    """Card 1 asked in steps: ``ask`` and ``shown`` do what its page would report."""

    def __init__(self, space) -> None:
        self.space = space
        self.rev = space.rev
        self.controller = space.voice._controller
        self.steps = FakeSteps(card_id=1)
        self.steps.on_turn = lambda: self.steps.show(self.card, None)
        self.steps.publish()
        self.rev.next()
        self.card = self.rev.card

    def ask(self, *answers: str) -> None:
        self.controller.card._accepted.declare(1, answers)
        self.steps.show(self.card, QUESTION)

    def choose(self, *options: str) -> None:
        self.controller.card._accepted.declare(1, options)
        self.controller._voice_input.expect(1, Expectation("choice", options))
        self.steps.show(self.card, QUESTION)

    def shown(self) -> None:
        self.steps.show(self.card, ANSWER)

    def say(self, words: str) -> None:
        self.space.stt.text = words
        self.space.listener.emit(SPEECH_STARTED, 400)
        self.space.listener.emit(TURN_ENDED, 1500)

    @property
    def phase(self) -> str:
        return self.controller.phase


@pytest.fixture
def asked(review):
    made = _Asked(review)
    yield made
    made.steps.withdraw()


def _with(**settings):
    return pytest.mark.parametrize("review", [settings], indirect=True)


class TestAskingAStep:
    def test_nothing_listens_until_a_step_is_asked(self, asked):
        assert asked.phase == "idle"

        asked.ask("Saturday")
        assert asked.phase == "waiting"
        asked.rev.fire(SETTLE_MS)

        assert asked.phase == "listening"

    def test_a_step_that_asks_for_no_answer_is_not_listened_to(self, asked):
        asked.steps.plays_only = True
        asked.ask()

        assert asked.phase == "idle" and asked.steps.heard == []
        assert not asked.space.voice._steps.may_record(asked.card)

    def test_switched_on_over_such_a_step_it_still_does_not_listen(self, asked):
        asked.steps.plays_only = True
        asked.ask()

        asked.space.voice._steps._switched(asked.card, True)

        assert asked.phase == "idle" and asked.steps.heard == []

    def test_the_answer_turns_the_step_judged_and_graded(self, asked):
        asked.ask("Saturday")
        asked.rev.fire(SETTLE_MS)
        asked.space.listener.ready()

        asked.say("Saturday")

        (spoken,) = asked.steps.turns
        assert (spoken.heard, spoken.right, spoken.picked) == ("Saturday", True, None)
        assert int(spoken.graded) >= 3
        assert spoken.graded.source is GradeSource.SPOKEN
        assert spoken.take and "take" not in repr(spoken)
        assert asked.steps.heard == [False]  # told the microphone was open
        assert asked.rev.state == "question"  # the card itself never turned

    def test_it_is_told_when_speech_begins_and_when_it_is_written_down(self, asked):
        """An open microphone is neither: the card's own clock starts with the first word."""
        asked.ask("Saturday")
        asked.rev.fire(SETTLE_MS)
        asked.space.listener.ready()
        assert asked.steps.phases == []

        asked.space.stt.text = "Saturday"
        asked.space.listener.emit(SPEECH_STARTED, 400)
        assert asked.steps.phases == ["speaking"]
        asked.space.listener.emit(TURN_ENDED, 1500)

        assert asked.steps.phases == ["speaking", "checking"]
        assert asked.steps.turns[0].right

    def test_esc_on_something_read_over_the_card_keeps_the_microphone(self, asked):
        """Esc closes the panel; what listened before listens again once it is closed. With
        nothing open, Esc is Voice Answer's again."""
        asked.ask("Saturday")
        asked.rev.fire(SETTLE_MS)
        assert asked.space.listener.listening
        reviewer = anki_compat.main_window().reviewer
        cancel = asked.space.voice._on_cancel
        asked.space.reading.hold("panel", 1)
        assert not asked.space.listener.listening

        assert cancel({}, reviewer) == {"ok": True}
        asked.space.reading.release("panel")
        asked.rev.fire(SETTLE_MS)
        assert asked.space.listener.listening

        cancel({}, reviewer)
        assert not asked.space.listener.listening

    def test_a_silent_listen_is_never_checked(self, asked):
        asked.ask("Saturday")
        asked.rev.fire(SETTLE_MS)
        for _ in range(LISTEN_AGAIN_TIMES + 1):
            asked.space.listener.emit(NO_SPEECH, 6000)

        assert asked.steps.phases == []

    @pytest.mark.parametrize("heard", ["Saturday", "Sat"])
    def test_any_accepted_form_is_right(self, asked, heard):
        asked.ask("Saturday", "Sat")
        asked.rev.fire(SETTLE_MS)

        asked.say(heard)

        assert asked.steps.turns[0].right

    def test_another_word_is_wrong_and_the_next_step_starts_clean(self, asked):
        asked.ask("Saturday")
        asked.rev.fire(SETTLE_MS)
        asked.say("Monday")
        assert asked.steps.turns[0].right is False

        asked.ask("seven")
        asked.rev.fire(SETTLE_MS)
        asked.say("seven")

        assert asked.steps.turns[1].right is True

    def test_silence_is_listened_to_again_then_it_is_no_answer(self, asked):
        asked.ask("Saturday")
        asked.rev.fire(SETTLE_MS)
        for _ in range(LISTEN_AGAIN_TIMES):
            asked.space.listener.emit(NO_SPEECH, 6000)
            assert asked.steps.turns == []
        asked.space.listener.emit(NO_SPEECH, 6000)

        (spoken,) = asked.steps.turns
        assert (spoken.heard, spoken.right, int(spoken.graded)) == ("", False, 1)

    def test_the_asker_hears_of_a_microphone_that_closed_with_no_answer(self, asked):
        asked.ask("Saturday")
        asked.rev.fire(SETTLE_MS)
        asked.space.listener.ready()
        assert asked.steps.closed == 0

        asked.controller.cancel()  # Esc

        assert asked.steps.closed == 1 and asked.steps.turns == []

    def test_a_pick_says_which_option_and_leaves_the_verdict_to_the_asker(self, asked):
        asked.choose("true", "false", "not given")
        asked.rev.fire(SETTLE_MS)

        asked.say("number two")

        (spoken,) = asked.steps.turns
        assert (spoken.picked, spoken.right, spoken.graded) == (1, None, None)


class TestWhatAStepIsHintedAndCheckedWith:
    def test_its_own_answers_and_context_never_the_cards_fields(self, asked):
        asked.steps.context_text = "Day: ___ morning"
        asked.ask("Saturday", "Sat")
        reader = asked.controller.card

        assert reader.expected(asked.card) == "Saturday\nSat"
        assert reader.model_answer(asked.card).key_phrases == ()
        hint = reader.hint(asked.card).card
        assert (hint.expected, hint.context) == ("Saturday\nSat", "Day: ___ morning")
        assert reader.box_answer(asked.card, "sat").text == "Sat"


class TestWhicheverIsFirstTurns:
    def test_the_time_up_first_closes_the_microphone(self, asked):
        asked.ask("Saturday")
        asked.rev.fire(SETTLE_MS)
        asked.space.listener.emit(SPEECH_STARTED, 400)

        asked.rev.fire(3000)  # Auto Flip's question delay, never held while it listens

        assert asked.steps.turns == [None]
        assert asked.phase == "idle" and not asked.space.listener.listening

    def test_the_answer_first_stops_the_timer(self, asked):
        asked.ask("Saturday")
        assert asked.rev.live(3000)
        asked.rev.fire(SETTLE_MS)

        asked.say("Saturday")

        assert not asked.rev.live(3000)

    def test_the_answers_time_goes_on_to_the_next_step(self, asked):
        asked.ask("Saturday")
        asked.rev.fire(SETTLE_MS)
        asked.say("Saturday")
        asked.shown()

        asked.rev.fire(ANSWER_DELAY_MS)

        assert asked.steps.turns[1:] == [None]
        assert asked.rev.graded == []


class TestTheAnswerSide:
    @_with(move_on_when_right=True, done_enabled=False)
    def test_a_right_answer_moves_on_to_the_next_step(self, asked):
        asked.ask("Saturday")
        asked.rev.fire(SETTLE_MS)
        asked.say("Saturday")

        asked.shown()
        asked.rev.fire(MEDIA_GRACE_MS)

        assert asked.steps.turns[1:] == [None]
        assert asked.rev.graded == [] and asked.rev.card.id == 1

    @_with(say_again_when_wrong=True, say_again_tries=2, done_enabled=False)
    def test_said_again_right_it_moves_on_and_the_grade_stays(
        self, asked, played, gui_hooks
    ):
        asked.ask("Saturday")
        asked.rev.fire(SETTLE_MS)
        asked.say("Monday")
        asked.shown()
        done = asked.space.voice._done
        assert done.action == "say_again"

        asked.rev.fire(done._reader.cue.settle_ms)
        asked.space.listener.ready()
        assert asked.steps.heard[-1] is True  # it listens for the answer said again
        asked.say("Saturday")
        assert len(played) == 1  # "Correct"
        _clip_plays(gui_hooks)
        asked.rev.fire(MEDIA_GRACE_MS)

        first, moved_on = asked.steps.turns
        assert first.right is False and moved_on is None

    @_with(move_on_when_right=True, done_enabled=False)
    def test_a_step_answered_by_hand_waits_as_a_typed_card_does(self, asked):
        asked.ask("Saturday")
        asked.rev.fire(SETTLE_MS)
        asked.say("Saturday")
        asked.steps.said = False  # the next one is typed, before it was asked

        asked.shown()

        assert asked.space.voice._done.action == "wait"

    @_with(say_verdict=True, done_enabled=False)
    def test_the_verdict_is_said_as_the_step_shows(self, asked, monkeypatch):
        said: list = []
        monkeypatch.setattr(asked.space.voice._steps, "_play", said.append)
        monkeypatch.setattr(asked.space.voice._verdict, "_tag", str)
        asked.ask("Saturday")
        asked.rev.fire(SETTLE_MS)
        asked.say("Monday")

        asked.shown()

        ((clip, pause),) = said
        assert clip.endswith(".mp3") and "silence" in pause

        asked.steps.show(asked.card, None)  # its audio is played again
        asked.shown()
        assert len(said) == 1

    @_with(move_on_when_right=True, done_enabled=False)
    @pytest.mark.parametrize(
        ("all_right", "action"), [(True, "move_on"), (False, "wait")]
    )
    def test_the_cards_own_back_moves_on_only_when_every_step_was_right(
        self, asked, all_right, action
    ):
        asked.ask("Saturday")
        asked.rev.fire(SETTLE_MS)
        asked.say("Saturday" if all_right else "Monday")
        asked.steps.right = all_right

        asked.rev._showAnswer()

        assert asked.space.voice._done.action == action

    @_with(done_enabled=True)
    def test_done_waits_until_every_answer_has_its_mark(self, asked):
        asked.ask("Saturday")
        asked.rev.fire(SETTLE_MS)
        asked.say("Monday")
        asked.steps.right = False
        asked.steps.no_mark = True
        asked.rev._showAnswer()
        asked.space.voice._press()
        done = asked.space.voice._done
        assert done.phase == "listening"

        asked.say("done")
        assert asked.rev.graded == [] and done.phase == "listening"

        asked.steps.no_mark = False  # the learner ticked it
        asked.say("done")
        assert len(asked.rev.graded) == 1


class TestTheRecordKey:
    def test_by_hand_a_press_records_and_a_second_hears(self, asked, monkeypatch):
        monkeypatch.setattr(asked.controller, "hands_free", lambda _card: False)
        asked.ask("Saturday")
        assert asked.phase == "idle"

        asked.space.voice._press()
        assert asked.phase == "recording" and asked.steps.heard == [False]
        assert asked.steps.phases == ["speaking"]  # the press starts the answer
        asked.space.stt.text = "Saturday"
        asked.space.voice._press()

        assert asked.steps.turns[0].right

    def test_pressed_while_the_audio_still_plays_the_step_is_asked_now(self, asked):
        asked.controller.card._accepted.declare(1, ["Saturday"])
        asked.steps.ask_now = lambda: asked.ask("Saturday")  # type: ignore[method-assign]

        asked.space.voice._press()

        assert asked.phase == "listening"

    def test_pressed_once_every_step_is_answered_nothing_records(self, asked):
        asked.space.voice._press()

        assert asked.steps.asked_now == 1 and asked.phase == "idle"


class TestTheCardsOwnSwitch:
    def test_off_the_microphone_closes_and_on_it_listens_again(
        self, asked, monkeypatch
    ):
        stored: dict = {}
        switch = CardSwitch.of("voice_answer")
        switch._config = type(
            "C", (), {"update_section": lambda _s, _o, v: stored.update(v)}
        )()
        monkeypatch.setattr(anki_compat, "card_note_type_name", lambda _c: "Interview")
        asked.ask("Saturday")
        asked.rev.fire(SETTLE_MS)
        assert switch.is_on(asked.card)

        assert switch.set_on(asked.card, False) is False
        assert asked.phase == "idle" and stored
        asked.steps.show(asked.card, QUESTION)
        assert asked.phase == "idle"

        assert switch.set_on(asked.card, True)
        assert asked.phase == "waiting"
