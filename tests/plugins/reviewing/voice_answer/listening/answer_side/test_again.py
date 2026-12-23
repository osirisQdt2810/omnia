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
    practise=False,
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
        practise=practise,
    )


class TestWhenTheLoopIsOver:
    """ "next" is the fallback once the tries run out; a match always ends it by itself."""

    def test_a_match_moves_on_whether_or_not_done_is_on(self):
        for done in (False, True):
            outcome = _again(done=done).outcome("Pounce.", "Pounce.")

            assert (outcome.move_on, outcome.then_done, outcome.stop) == (
                True,
                False,
                False,
            )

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
        outcome = _again().outcome("pounced", "pounced")

        assert (outcome.move_on, outcome.clip, outcome.stop) == (
            False,
            INCORRECT,
            False,
        )
        assert outcome.message == "Not quite — heard: “pounced”. Say it again."

    def test_the_last_try_stops(self):
        again = _again(tries=2)

        first, last = (again.outcome("bounce", "bounce") for _ in range(2))

        assert (first.stop, last.stop, again.misses) == (False, True, 2)

    def test_zero_tries_never_stops(self):
        again = _again(tries=0)

        outcomes = [again.outcome("bounce", "bounce") for _ in range(20)]

        assert not any(o.stop for o in outcomes)

    def test_nothing_heard_is_no_try(self):
        again = _again(tries=1)

        outcome = again.outcome("", "")

        assert outcome == type(outcome)() and again.misses == 0


class TestHowItListens:
    def test_in_the_first_answers_language_with_an_answers_timings(self):
        again = _again()

        assert again.language == "en"
        assert again.endpointing.max_speech_ms == 60_000
        assert again.endpointing.start_timeout_ms == REARM_MS
        assert again.settle_ms == _SETTLE_MS and again.idle_ms == 300_000


class TestKeepPractising:
    """A right try keeps it listening; "done" moves on from then."""

    def test_a_right_try_says_correct_and_does_not_move_on(self):
        outcome = _again(practise=True).outcome("Pounce.", "Pounce.")

        assert (outcome.move_on, outcome.then_done, outcome.stop, outcome.clip) == (
            False,
            False,
            False,
            CORRECT,
        )
        assert "“done”" in outcome.message

    def test_done_moves_on_only_once_it_was_right(self):
        again = _again(practise=True)

        assert again.outcome("done", "done").move_on is False
        again.outcome("pounce", "pounce")
        assert again.outcome("Done.", "Done.").move_on is True

    def test_a_miss_after_it_was_right_is_no_try(self):
        again = _again(tries=1, practise=True, done=True)
        again.outcome("pounce", "pounce")

        outcome = again.outcome("bounce", "bounce")

        assert (outcome.clip, outcome.then_done, outcome.stop) == (
            INCORRECT,
            False,
            False,
        )
        assert again.misses == 0


def _items_back(*, word_too: bool) -> DoneSetup:
    """The back with the item "leap" moving on ("done" too while ``word_too``)."""
    return DoneSetup(enabled=True, word_too=word_too).with_items(
        ("leap",), "en", lambda text: "leap" if "leap" in text else None
    )


def _vietnamese_items_back() -> DoneSetup:
    """The back with the Vietnamese item "nhảy" moving on, "done" off."""
    return DoneSetup(enabled=True, word_too=False).with_items(
        ("nhảy",), "vi", lambda text: "nhảy" if "nhảy" in text else None
    )


class TestWithItems:
    """Once the loop is over, the words say what the back accepts: its items, "done" only
    while it is accepted."""

    def test_practising_names_the_items_and_not_done_when_it_is_off(self):
        again = _again(practise=True, back=_items_back(word_too=False))

        outcome = again.outcome("Pounce.", "Pounce.")

        assert (
            outcome.message
            == "Right. Say it again to practise. Say one of: leap, to move on."
        )

    def test_practising_names_done_too_while_it_is_on(self):
        again = _again(practise=True, back=_items_back(word_too=True))

        outcome = again.outcome("Pounce.", "Pounce.")

        assert outcome.message == (
            "Right. Say it again to practise. Say one of: leap, or “done”, to move on."
        )

    def test_out_of_tries_names_the_items_and_next(self):
        again = _again(tries=1, back=_items_back(word_too=False))

        outcome = again.outcome("bounce", "bounce")

        assert outcome.message == (
            "Not quite — heard: “bounce”. Say one of: leap, or “next”, to move on."
        )

    def test_once_right_a_take_is_heard_in_either_language(self):
        english = _again(practise=True, back=_items_back(word_too=False))
        vietnamese = _again(practise=True, back=_vietnamese_items_back())

        for again in (english, vietnamese):
            assert again.language == "en"
            again.outcome("pounce", "pounce")

        assert (english.language, vietnamese.language) == ("en", "")

    def test_practising_moves_on_by_an_item_not_by_done_when_it_is_off(self):
        again = _again(practise=True, back=_items_back(word_too=False))

        right = again.outcome("pounce", "pounce")

        assert "done" not in right.message and "leap" in right.message
        assert again.outcome("done", "done").move_on is False
        assert again.outcome("leap", "leap").move_on is True

    def test_practising_names_the_item_that_moved_on(self):
        again = _again(practise=True, back=_items_back(word_too=False))
        again.outcome("pounce", "pounce")

        assert again.outcome("leap", "leap").item == "leap"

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
        assert again.misses == 0

    def test_once_a_practice_try_was_right_what_moves_on_is_accepted(self):
        again = _again(practise=True, done=True)
        assert not again.accepts("done")

        again.outcome("pounce", "pounce")

        assert again.accepts("Done.")
