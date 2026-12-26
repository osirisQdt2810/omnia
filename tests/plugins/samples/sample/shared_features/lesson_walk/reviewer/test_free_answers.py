"""Answers in the learner's own words, on the walker: the ticks, the teacher's note whenever it
comes, a long answer held open, and what is read over the card."""

from __future__ import annotations

import types

import pytest

from omnia.core.components import services
from omnia.core.reviewer.ease_pipeline import GradeSource, MeasuredEase
from omnia.core.reviewer.side import CardSteps, SpokenStep
from omnia.core.system import anki_compat
from omnia.plugins.samples.sample.shared_features.lesson_walk.reviewer.answers import (
    IdeaAnswers,
)
from omnia.plugins.samples.sample.shared_features.lesson_walk.reviewer.held import (
    HeldAnswer,
)
from tests.plugins.samples.sample.shared_features.lesson_walk.reviewer.test_walker import (
    env,
)

__all__ = ["env"]

_CHECKS = ["Answers first", "Adds a detail", "Two sentences"]
_FREE = [
    {"label": name, "free": True, "question": f"{name}?", "role": "Part 1"}
    | {"checks": _CHECKS}
    for name in ("Music", "Films")
]
_WORDS = [
    {
        "label": "1",
        "answer": "It is my old lamp.",
        "words": True,
        "loose": True,
        "checks": ["Every word", "The same stress"],
    }
]
_NOTE = {
    "ticks": [True, True, True],
    "good": "Good.",
    "fix": "Fix.",
    "better": "Better.",
    "error": "",
}


class _Writer:
    """Writes the notes a test tells it to, when it tells it to."""

    def __init__(self, on: bool = True, fails: bool = False) -> None:
        self.on = on
        self.fails = fails
        self.asked: list = []

    def writes(self, card) -> bool:
        return self.on

    def ask(self, card, request, done) -> None:
        if self.fails:
            raise RuntimeError("no model")
        self.asked.append((request, done))

    def write(self, at: int = 0, **note) -> None:
        self.asked[at][1]({**_NOTE, **note})


class _Practice:
    """Voice Answer's held turn: what is said is written down when the test says so."""

    def __init__(self) -> None:
        self.reports: list = []
        self.released = 0

    def hold(self, report):
        self.reports.append(report)
        return self._release

    def _release(self) -> None:
        self.released += 1

    def heard(self, text: str, at: int = -1, error: str = "") -> None:
        self.reports[at]({"done": True, "text": text, "error": error})


@pytest.fixture
def writer():
    found = _Writer()
    services.provide(IdeaAnswers.WRITER, found)
    yield found
    services.revoke(IdeaAnswers.WRITER)


@pytest.fixture
def practice():
    found = _Practice()
    services.provide(HeldAnswer.VOICE, found)
    yield found
    services.revoke(HeldAnswer.VOICE)


@pytest.fixture
def free(env):
    """A lesson of two free answers, begun; a share of the ticks is graded."""

    def share(_card, part):
        ease = 3 if part >= 0.8 else 2 if part >= 0.5 else 1
        return MeasuredEase(ease, part, GradeSource.CHOICE)

    env.marks.share = share
    env.page.ideas = _FREE
    env.show()
    env.page.begin()
    return env


def _give(env, text="", index=0, **more):
    return env.page.send("answer", index=index, text=text, right=False, **more)["mark"]


def _noted(env) -> list[dict]:
    return [m for m in env.page.told if m["type"] == "note"]


def _lowest(env):
    return env.lesson._grader.grade(env.card, 3)


class TestWithNobodyToReadIt:
    def test_the_learner_ticks_it_and_the_ticks_grade_it(self, free):
        mark = _give(free, "I like jazz.")
        assert (mark["own"], mark["pending"], mark["ticks"]) == (True, False, [])
        assert mark["grade"] == ""

        reply = free.page.send("tick", index=0, ticks=[True, True, False])

        assert reply["mark"]["grade"] == "Hard" and reply["mark"]["own"]
        assert reply["line"].startswith("Music Hard")

    def test_the_back_waits_for_the_ticks_whoever_would_move_it_on(self, free):
        _give(free, "I like jazz.")
        _give(free, "On the bus.", index=1)
        assert not CardSteps.any_unmarked(free.card)  # still under way
        free.back()
        assert CardSteps.any_unmarked(free.card)

        free.page.send("tick", index=0, ticks=[True] * 3)
        assert CardSteps.any_unmarked(free.card)
        free.page.send("tick", index=1, ticks=[True] * 3)

        assert not CardSteps.any_unmarked(free.card)

    def test_said_with_nobody_listening_is_no_missing_answer(self, free):
        mark = _give(free, aloud=True)

        assert (mark["own"], mark["grade"], mark["heard"]) == (True, "", "")

    def test_no_answer_meets_nothing_and_asks_nobody(self, free, writer):
        mark = _give(free, expired=True)

        assert (mark["ticks"], mark["grade"]) == ([False] * 3, "Again")
        assert writer.asked == [] and not mark["own"]

    @pytest.mark.parametrize("ticks", [None, [], [True], [1, 0, 1], "yes"])
    def test_ticks_that_are_not_one_for_each_check_are_refused(self, free, ticks):
        _give(free, "I like jazz.")

        assert free.page.send("tick", index=0, ticks=ticks)["ok"] is False
        assert free.page.send("tick", index=1, ticks=[True] * 3)["ok"] is False

    @pytest.mark.parametrize("broken", [_Writer(on=False), _Writer(fails=True)])
    def test_a_writer_that_is_off_or_fails_leaves_it_to_the_learner(self, free, broken):
        services.provide(IdeaAnswers.WRITER, broken)
        mark = _give(free, "I like jazz.")
        services.revoke(IdeaAnswers.WRITER)

        assert (mark["own"], mark["pending"]) == (True, False)


class TestATeachersNote:
    def test_it_is_asked_with_the_question_and_the_checks(self, free, writer):
        mark = _give(free, "I like jazz.")

        assert mark["pending"] and not mark["own"]
        ((request, _done),) = writer.asked
        assert request == {
            "question": "Music?",
            "context": "",
            "role": "Part 1",
            "checks": _CHECKS,
            "facts": False,
            "full": "",
            "text": "I like jazz.",
            "spoken": False,
        }

    def test_it_ticks_and_grades_once_it_is_there(self, free, writer):
        _give(free, "I like jazz.")
        writer.write(ticks=[True, True, False])

        (told,) = _noted(free)
        assert (told["index"], told["grade"], told["pending"]) == (0, "Hard", False)
        assert told["note"]["fix"] == "Fix." and "line" not in told

    def test_it_may_come_after_the_card_was_turned_over(self, free, writer):
        _give(free, "I like jazz.")
        _give(free, "I like films.", index=1)
        free.page.send("finish")
        free.back()
        assert _lowest(free) is None

        writer.write(0)
        writer.write(1, ticks=[True, False, False])

        assert _noted(free)[-1]["line"] == "Music Good · Films Again → Again"
        assert int(_lowest(free)) == 1

    def test_one_for_another_showing_is_dropped(self, free, writer):
        _give(free, "I like jazz.")
        free.hooks.reviewer_did_answer_card.fire(free.reviewer, free.card, 3)
        free.show()
        free.page.begin()

        writer.write()

        assert _noted(free) == []

    def test_the_learners_own_ticks_stand(self, free, writer):
        _give(free, "I like jazz.")
        free.page.send("tick", index=0, ticks=[True, False, False])
        writer.write()

        told = _noted(free)[-1]
        assert (told["ticks"], told["own"]) == ([True, False, False], True)
        assert told["note"]["good"] == "Good."

    def test_a_note_without_ticks_leaves_them_to_the_learner(self, free, writer):
        _give(free, "I like jazz.")
        writer.write(ticks=None, error="Not sure.")

        told = _noted(free)[-1]
        assert (told["own"], told["grade"], told["note"]["error"]) == (
            True,
            "",
            "Not sure.",
        )

    def test_an_answer_said_aloud_gets_one_too(self, free, writer):
        free.page.play_and_ask()

        CardSteps.of(free.card).go_on(SpokenStep("I like jazz", right=False))

        assert writer.asked[0][0]["spoken"] is True
        (told,) = [m for m in free.page.told if m["type"] == "mark"]
        assert told["pending"] and told["spoken"]

    def test_not_knowing_the_facts_is_no_answer_and_nobody_reads_it(self, free, writer):
        free.page.ideas = [{**idea, "facts": True} for idea in _FREE]
        free.page.begin()
        free.page.play_and_ask()

        CardSteps.of(free.card).go_on(SpokenStep("I don't know."))

        (told,) = [m for m in free.page.told if m["type"] == "mark"]
        assert (told["heard"], told["grade"], told["pending"]) == ("", "Again", False)
        assert writer.asked == []

    def test_to_an_examiner_it_is_words_like_any_other(self, free, writer):
        free.page.play_and_ask()

        CardSteps.of(free.card).go_on(SpokenStep("I don't know."))

        assert len(writer.asked) == 1


class TestSaidAgainWordForWord:
    @pytest.fixture
    def again(self, free):
        free.page.ideas = _WORDS
        free.page.begin()
        return free

    def test_its_share_of_the_words_grades_it(self, again):
        again.page.play_and_ask()
        CardSteps.of(again.card).go_on(SpokenStep("it is my lamp", right=False))

        (told,) = [m for m in again.page.told if m["type"] == "mark"]
        assert (told["percent"], told["grade"], told["right"]) == (80, "Good", True)

    def test_said_with_nobody_listening_the_learner_ticks_it(self, again):
        mark = _give(again, aloud=True)

        assert mark["free"] and mark["own"]
        assert again.page.send("tick", index=0, ticks=[True, False])["ok"]


class TestALongAnswerHeldOpen:
    @pytest.fixture
    def talk(self, free, practice, writer):
        free.switches["voice_answer"].on = True
        return free

    def _hold(self, env, on: bool) -> dict:
        return env.page.send("hold", index=0, on=on)

    def test_it_is_heard_until_it_is_said_to_be_over(self, talk, practice, writer):
        assert self._hold(talk, True) == {"ok": True}
        assert self._hold(talk, False) == {"ok": True}
        assert practice.released == 1 and writer.asked == []

        practice.heard("I repaired a lamp")

        (told,) = [m for m in talk.page.told if m["type"] == "mark"]
        assert told["heard"] == "I repaired a lamp" and told["pending"]
        assert len(writer.asked) == 1

    def test_reading_something_lets_the_microphone_go_and_takes_it_back(
        self, talk, practice
    ):
        self._hold(talk, True)
        talk.page.send("reading", on=True)
        assert practice.released == 1 and talk.ctx.reading.held(7)
        talk.page.send("reading", on=False)
        assert len(practice.reports) == 2 and not talk.ctx.reading.held(7)
        self._hold(talk, False)
        practice.heard("and a radio", 1)
        practice.heard("I repaired a lamp", 0)

        (told,) = [m for m in talk.page.told if m["type"] == "mark"]
        assert told["heard"] == "I repaired a lamp and a radio"

    @pytest.mark.parametrize("error", ["", "no sound"])
    def test_nothing_heard_is_the_learners_to_tick(self, talk, practice, error):
        self._hold(talk, True)
        self._hold(talk, False)
        practice.heard("", error=error)

        (told,) = [m for m in talk.page.told if m["type"] == "mark"]
        assert (told["own"], told["grade"]) == (True, "")

    def test_with_voice_off_or_no_voice_answer_nobody_listens(self, talk):
        talk.switches["voice_answer"].on = False
        assert self._hold(talk, True)["ok"] is False
        talk.switches["voice_answer"].on = True
        services.revoke(HeldAnswer.VOICE)
        assert self._hold(talk, True)["ok"] is False
        assert self._hold(talk, False)["ok"] is False

    def test_a_microphone_that_fails_does_not_stop_the_talk(self, talk, practice):
        def broken(_report):
            raise OSError("no device")

        practice.hold = broken

        assert self._hold(talk, True)["ok"] is False

    def test_turned_over_meanwhile_it_is_no_answer(self, talk, practice):
        self._hold(talk, True)
        talk.back()
        practice.heard("I repaired a lamp")

        assert [m for m in talk.page.told if m["type"] == "mark"] == []
        assert practice.released == 1


class TestAnswersNobodyTicked:
    """The press stands and Auto Flip waits: a Good nobody meant must never be recorded."""

    @pytest.fixture
    def flip(self):
        """What Auto Flip was told of the card's back."""
        told: list[str] = []
        runtime = types.SimpleNamespace(
            **{
                call: lambda _card_id, call=call: told.append(call)
                for call in ("leave_grade", "hold_answer", "release_answer")
            }
        )
        services.provide("auto_flip.runtime", runtime)
        yield told
        services.revoke("auto_flip.runtime")

    def _over(self, env) -> None:
        env.page.send("finish")
        env.back()

    def test_one_good_and_one_unticked_leaves_the_press_as_it_is(self, free, flip):
        _give(free, "I like jazz.")
        free.page.send("tick", index=0, ticks=[True] * 3)
        _give(free, "I like films.", index=1)
        self._over(free)

        assert flip == ["leave_grade"]
        for pressed in (1, 2, 3, 4):
            decided = free.ctx.ease.decide(free.card, pressed, ease_max=4)
            assert decided.final == pressed
        (status,) = free.ctx.ease.describe_all(free.card)
        assert "no ticks yet" in status.reason

    def test_ticked_on_the_back_it_is_graded_after_all(self, free, flip):
        _give(free, aloud=True)
        _give(free, aloud=True, index=1)
        self._over(free)
        free.page.send("tick", index=0, ticks=[True] * 3)
        free.page.send("tick", index=1, ticks=[True, True, False])

        assert int(_lowest(free)) == 2

    def test_a_note_still_coming_holds_the_timer_until_it_is_there(
        self, free, writer, flip
    ):
        _give(free, "I like jazz.")
        _give(free, "I like films.", index=1)
        self._over(free)
        assert flip == ["hold_answer"]

        writer.write(0)
        assert flip == ["hold_answer"] * 2
        writer.write(1)

        assert flip[-1] == "release_answer" and int(_lowest(free)) == 3

    def test_a_note_that_fails_leaves_the_card_to_the_learner(self, free, writer, flip):
        _give(free, "I like jazz.")
        _give(free, "I like films.", index=1)
        writer.write(0)
        self._over(free)
        writer.write(1, ticks=None, error="overloaded")

        assert flip == ["hold_answer", "leave_grade"] and _lowest(free) is None

    def test_a_lesson_all_ticked_is_nobody_elses_business(self, free, flip):
        for index in (0, 1):
            _give(free, "I like jazz.", index=index)
            free.page.send("tick", index=index, ticks=[True] * 3)
        self._over(free)

        assert flip == [] and int(_lowest(free)) == 3


class TestWhenTheTimeRunsOut:
    """With nobody listening an empty box is no missing answer: it may have been said."""

    @pytest.mark.parametrize(
        ("heard", "listened"),
        [((), False), (("listening",), True), (("listening", "deaf"), False)],
    )
    def test_the_page_is_told_whether_somebody_listened(self, free, heard, listened):
        free.page._on_expire = lambda _message: None
        free.page.play_and_ask()
        steps = CardSteps.of(free.card)
        for what in heard:
            getattr(steps, what)()
        steps.go_on()

        assert free.page.told[-1]["type"] == "expire"
        assert free.page.told[-1]["listened"] is listened

    def test_said_aloud_meanwhile_it_waits_for_the_ticks(self, free):
        mark = _give(free, expired=True, aloud=True)

        assert (mark["own"], mark["ticks"], mark["grade"]) == (True, [], "")


class TestATalkFarTooShort:
    def test_is_hard_at_most_whoever_ticks_it(self, free, practice, writer):
        free.switches["voice_answer"].on = True
        free.page.send("hold", index=0, on=True)
        free.page.send("hold", index=0, on=False, short=True)
        practice.heard("An old lamp.")
        writer.write()

        told = _noted(free)[-1]
        assert (told["grade"], told["right"], told["short"]) == ("Hard", False, True)
        ticked = free.page.send("tick", index=0, ticks=[True] * 3)["mark"]
        assert ticked["grade"] == "Hard"

    def test_covering_little_it_is_still_again(self, free):
        _give(free, aloud=True, short=True)

        reply = free.page.send("tick", index=0, ticks=[True, False, False])
        assert reply["mark"]["grade"] == "Again"


class TestWhatTheCardCountsItself:
    """A figure in an overview, a part far too short: the page counts them, nobody judges."""

    def test_a_check_it_counted_as_not_done_is_ticked_by_no_teacher(self, free, writer):
        _give(free, "Overall, it rose to 190.", short=True, unmet=[2])
        writer.write()

        told = _noted(free)[-1]
        assert told["ticks"] == [True, True, False]
        assert (told["grade"], told["short"]) == ("Hard", True)

    def test_the_learner_may_change_the_tick_and_not_pass_the_limit(self, free, writer):
        _give(free, "Overall, it rose to 190.", short=True, unmet=[2])
        writer.write()
        _give(free, "Another part.", index=1)
        writer.write(1)

        mark = free.page.send("tick", index=0, ticks=[True] * 3)["mark"]
        assert (mark["ticks"], mark["grade"]) == ([True] * 3, "Hard")
        free.back()
        assert _lowest(free) == 2, "what the review log gets"

    @pytest.mark.parametrize("first", ["note", "count"])
    def test_of_an_answer_said_aloud_it_is_told_afterwards(self, free, writer, first):
        free.lesson._steps.ask(0)
        free.lesson._steps.go_on(SpokenStep("Overall, it rose to 190."))
        if first == "note":
            writer.write()
        reply = free.page.send("count", index=0, short=True, unmet=[2])
        if first == "count":
            writer.write()

        mark = free.lesson.walk_of(free.card).mark_of(0)
        assert reply["ok"] and mark.ticks == (True, True, False)
        assert mark.grade == "Hard" and mark.short

    def test_an_idea_not_answered_has_nothing_to_count(self, free):
        assert free.page.send("count", index=1, short=True)["ok"] is False

    @pytest.mark.parametrize("unmet", [None, "2", [None, "x", -1], [9]])
    def test_what_is_no_check_is_left_out(self, free, writer, unmet):
        _give(free, "Overall, it rose.", unmet=unmet)
        writer.write()

        assert _noted(free)[-1]["grade"] == "Good"


class TestWhetherSomebodyTeaches:
    def test_the_page_learns_it_as_it_begins(self, free, writer):
        assert free.page.begin()["teacher"] is True
        writer.on = False
        assert free.page.begin()["teacher"] is False


class TestReadingOverTheCard:
    def test_another_card_is_not_held_by_what_was_read_here(self, free):
        free.page.send("reading", on=True)
        assert free.ctx.reading.held(7)

        free.hooks.reviewer_did_answer_card.fire(free.reviewer, free.card, 3)

        assert not free.ctx.reading.held(7)

    def test_only_the_live_card_may_hold(self, free):
        assert free.page.send("reading", card_id=9, on=True)["ok"] is False
        assert not free.ctx.reading.held(7)


class TestWhoseTurnItIs:
    def test_speaking_and_checking_reach_the_page(self, free, monkeypatch):
        free.page.play_and_ask()
        steps = CardSteps.of(free.card)
        assert anki_compat.reviewer_side() == "question"

        steps.speaking()
        steps.checking()

        assert free.page.types()[-2:] == ["speaking", "checking"]
