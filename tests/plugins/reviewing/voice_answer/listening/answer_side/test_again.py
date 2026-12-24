"""``listening/answer_side/again``: the answer said again after a wrong one."""

from __future__ import annotations

from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.feedback.verdict import CORRECT, INCORRECT
from omnia.plugins.reviewing.voice_answer.listening.answer_side.again import SayAgain
from omnia.plugins.reviewing.voice_answer.listening.answer_side.setup import (
    REARM_MS,
    DoneSetup,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition import (
    HintCard,
    NoHint,
)
from omnia.plugins.reviewing.voice_answer.listening.voice_result import VoiceResult
from omnia.plugins.reviewing.voice_answer.matching.checker import AnswerChecker
from omnia.plugins.reviewing.voice_answer.matching.reference import ModelAnswer

_SETTINGS = VoiceAnswerSettings()
#: The back's "Start listening after", as the default settings set it.
_SETTLE_MS = round(_SETTINGS.done_listen_after_seconds * 1000)


def _again(
    tries: int = 3,
    answer: str = "pounce",
    *,
    done=False,
    stay=False,
    back=None,
) -> SayAgain:
    first = VoiceResult(7, "pounds", answer=ModelAnswer(answer), language="en")
    checker = AnswerChecker(_SETTINGS, embedder=lambda: None, llm=lambda: None)
    return SayAgain(
        first,
        checker,
        NoHint(HintCard()),
        _SETTINGS,
        tries,
        done=back or DoneSetup(enabled=done),
        stay=stay,
    )


class TestWhenTheLoopIsOver:
    """What moves on is listened for next ("next" when the answer was never said right)."""

    def test_a_match_with_done_off_moves_on(self):
        outcome = _again(done=False).outcome("Pounce.", "Pounce.")

        assert (outcome.move_on, outcome.then_done, outcome.stop) == (
            True,
            False,
            False,
        )

    def test_a_match_moves_on_with_done_on_too(self):
        outcome = _again(done=True).outcome("Pounce.", "Pounce.")

        assert (outcome.move_on, outcome.then_done) == (True, False)

    def test_out_of_tries_with_done_off_the_card_waits(self):
        outcome = _again(tries=1, done=False).outcome("bounce", "bounce")

        assert (outcome.move_on, outcome.then_done, outcome.stop) == (
            False,
            False,
            True,
        )

    def test_out_of_tries_hands_over_to_the_word_next(self):
        outcome = _again(tries=1, done=True).outcome("bounce", "bounce")

        assert (outcome.then_done, outcome.stop, outcome.clip, outcome.then_word) == (
            True,
            False,
            INCORRECT,
            "next",
        )


class TestWhatATakeComesTo:
    def test_the_answer_said_right_moves_on_after_correct(self):
        outcome = _again().outcome("Pounce.", "Pounce.")

        assert (outcome.move_on, outcome.clip, outcome.message) == (True, CORRECT, "")

    def test_a_wrong_one_says_not_quite_and_goes_on(self):
        outcome = _again().outcome("pounds", "pounds")

        assert (outcome.move_on, outcome.clip, outcome.stop) == (
            False,
            INCORRECT,
            False,
        )
        assert outcome.message == "Not quite — heard: “pounds”. Say it again."

    def test_the_last_try_stops(self):
        again = _again(tries=2)

        first, last = (again.outcome("bounce", "bounce") for _ in range(2))

        assert (first.stop, last.stop, again.tried) == (False, True, 2)

    def test_zero_tries_never_stops(self):
        again = _again(tries=0)

        outcomes = [again.outcome("bounce", "bounce") for _ in range(20)]

        assert not any(o.stop for o in outcomes)

    def test_nothing_heard_is_no_try(self):
        again = _again(tries=1)

        outcome = again.outcome("", "")

        assert outcome == type(outcome)() and again.tried == 0


class TestWhatTheButtonSays:
    """Which try it listens for, and nothing of the step after it."""

    def test_the_title_counts_the_tries_with_words(self):
        again = _again(back=_items_back(word_too=True))
        titles = [again.prompt("R")]
        for heard in ("bounce", "", "pounds"):
            again.outcome(heard, heard)
            titles.append(again.prompt("R"))

        assert [title for _label, title in titles] == [
            "Try 1 of 3",
            "Try 2 of 3",
            "Try 2 of 3",
            "Try 3 of 3",
        ]
        assert {label for label, _title in titles} == {"Say it again…"}

    def test_with_no_limit_there_is_no_total(self):
        assert _again(tries=0).prompt("R")[1] == "Try 1"


class TestHowItListens:
    def test_in_the_first_answers_language_with_an_answers_timings(self):
        again = _again()

        assert again.language == "en"
        assert again.endpointing.max_speech_ms == 60_000
        assert again.endpointing.start_timeout_ms == REARM_MS
        assert again.settle_ms == _SETTLE_MS and again.idle_ms == 300_000


class TestStayOnTheCard:
    """Saying it right ends the loop either way: the setting only says whether the card moves on
    or stays for what moves it on next."""

    def test_right_goes_to_say_a_word_at_once_and_asks_for_no_more_tries(self):
        again = _again(stay=True, back=_items_back(word_too=True))

        right = again.outcome("pounce", "pounce")

        assert (right.move_on, right.then_done, right.then_word) == (
            False,
            True,
            "done",
        )
        assert (right.clip, right.message) == (CORRECT, "")

    def test_with_say_a_word_off_the_card_waits(self):
        right = _again(stay=True).outcome("Pounce.", "Pounce.")

        assert (right.move_on, right.then_done, right.stop, right.clip) == (
            False,
            False,
            True,
            CORRECT,
        )

    def test_wrong_is_tried_again_whatever_it_says(self):
        for stay in (False, True):
            again = _again(tries=2, stay=stay, done=True)
            first, last = (again.outcome("bounce", "bounce") for _ in range(2))

            assert (first.then_done, last.then_done, last.then_word) == (
                False,
                True,
                "next",
            )


def _items_back(*, word_too: bool) -> DoneSetup:
    """The back with the item "leap" moving on ("done" too while ``word_too``)."""
    return DoneSetup(enabled=True, word_too=word_too).with_items(
        ("leap",), "en", lambda text: "leap" if "leap" in text else None
    )


class TestWithItems:
    """The items are the next step's: never listened for, or named, while the loop runs."""

    def test_an_item_or_done_said_in_the_loop_is_one_more_wrong_try(self):
        again = _again(stay=True, back=_items_back(word_too=True))

        for word in ("leap", "done"):
            outcome = again.outcome(word, word)
            assert (outcome.clip, outcome.move_on) == (INCORRECT, False)

    def test_out_of_tries_leaves_the_items_to_the_next_step(self):
        again = _again(tries=1, back=_items_back(word_too=False))

        outcome = again.outcome("bounce", "bounce")

        assert outcome.message == "Not quite — heard: “bounce”."
        assert (outcome.then_done, outcome.then_word) == (True, "next")

    def test_the_answer_said_again_is_never_asked_for_aloud(self):
        assert _again(back=_items_back(word_too=False)).asking == ""


class TestEarlyAccept:
    """What a take so far is read as at a short pause: right or not, nothing counted."""

    def test_a_word_or_a_short_answer_is_short(self):
        assert _again().short
        assert _again(answer="pay it off in the long run").short

    def test_a_multi_line_answer_or_one_with_key_phrases_is_not(self):
        assert not _again(answer="pounce\nspring").short
        first = VoiceResult(
            7, "x", answer=ModelAnswer("It pays off.", ("pay off",)), language="en"
        )
        checker = AnswerChecker(_SETTINGS, embedder=lambda: None, llm=lambda: None)
        again = SayAgain(first, checker, NoHint(HintCard()), _SETTINGS, 3)

        assert not again.short

    def test_a_right_take_is_accepted_and_a_wrong_one_is_no_try(self):
        again = _again(tries=1)

        assert not again.accepts("bounce")
        assert not again.accepts("")
        assert again.accepts("Pounce.")
        assert again.tried == 0
