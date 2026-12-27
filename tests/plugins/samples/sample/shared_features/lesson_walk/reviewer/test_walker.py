"""The messages of a lesson card's page: whose they must be, what each answers, the lock, the
switches, and that nothing is left behind."""

from __future__ import annotations

import types

import pytest

from omnia.core.components import services
from omnia.core.components.config.note_types import CardSwitch
from omnia.core.reviewer.answer_events import AnswerEvents
from omnia.core.reviewer.ease_pipeline import (
    AnswerMarks,
    EasePipeline,
    GradeSource,
    MeasuredEase,
)
from omnia.core.reviewer.reading_pause import ReadingPause
from omnia.core.reviewer.side import ANSWER, QUESTION, CardSteps, SpokenStep
from omnia.core.reviewer.voice_input import VoiceInput
from omnia.core.reviewer.web_injector import WebInjector
from omnia.core.system import anki_compat
from omnia.plugins.samples.sample.scope import FeatureScope
from omnia.plugins.samples.sample.shared_features.lesson_walk.config import (
    LessonWalkNoteType,
    LessonWalkSettings,
)
from omnia.plugins.samples.sample.shared_features.lesson_walk.reviewer import (
    LessonReviewer,
)
from omnia.plugins.samples.sample.shared_features.lesson_walk.reviewer.steps import (
    MEASURER,
)
from omnia.plugins.samples.sample.shared_features.lesson_walk.reviewer.walker import (
    MARKER,
    MOST_LEFT,
)
from tests.plugins.samples.sample.shared_features.lesson_walk.reviewer.lesson_fakes import (
    IDEAS,
    FakePage,
)

_PICKS = [
    {
        "label": "Q1",
        "answer": "FALSE",
        "options": ["TRUE", "FALSE", "NOT GIVEN"],
        "context": "Rain runs off the roads.",
    }
]

#: What a quiz asks besides words and options.
_KEYED = [
    {"label": "Rate", "kind": "number", "answer": "0.84", "near": 0.001},
    {
        "label": "Steps",
        "kind": "order",
        "options": ["Read it", "Open it"],
        "answer": "2 1",
    },
]


class _Marks(AnswerMarks):
    def __init__(self) -> None:
        self.asked: list = []

    def typed(self, card, expected, text, *, loose=False):
        self.asked.append((tuple(expected), text, loose))
        return MeasuredEase(3, 1.0, GradeSource.TYPED)

    def choice(self, card, right, elapsed_ms):
        self.asked.append((right, elapsed_ms))
        return MeasuredEase(3 if right else 1, float(right), GradeSource.CHOICE)


class _Switch(CardSwitch):
    """A feature's switch, held in memory."""

    def __init__(self, owner: str) -> None:
        self._owner = owner
        self.on = False

    def is_on(self, card) -> bool:
        return self.on

    def set_on(self, card, on: bool) -> bool:
        self.on = on
        return on


@pytest.fixture
def env(monkeypatch, gui_hooks):
    card = types.SimpleNamespace(id=7, reps=3)
    reviewer = types.SimpleNamespace(
        card=card, state=QUESTION, web=types.SimpleNamespace(eval=lambda _js: None)
    )
    reviewer._showAnswer = lambda: setattr(reviewer, "state", ANSWER)
    window = types.SimpleNamespace(reviewer=reviewer)
    monkeypatch.setattr(anki_compat, "main_window", lambda: window)
    space = types.SimpleNamespace(front=f"<div {MARKER}>", note_type="Dialogues")
    monkeypatch.setattr(anki_compat, "card_note_type_name", lambda _c: space.note_type)
    monkeypatch.setattr(
        anki_compat, "card_template_sources", lambda _c: (space.front, "")
    )
    held: list = []
    monkeypatch.setattr(
        anki_compat, "hold_reviewer_typing_keys", lambda on, owner: held.append(on)
    )
    enters: dict = {}
    monkeypatch.setattr(
        anki_compat, "wrap_reviewer_enter_key", lambda fn, o: enters.update({o: fn})
    )
    monkeypatch.setattr(
        anki_compat, "restore_reviewer_enter_key", lambda o: enters.pop(o, None)
    )
    tips: list = []
    monkeypatch.setattr(
        anki_compat, "show_tooltip", lambda text, *_a: tips.append(text)
    )
    web = WebInjector()
    ctx = types.SimpleNamespace(
        web=web,
        ease=EasePipeline(),
        voice=VoiceInput(web),
        answers=AnswerEvents(web),
        reading=ReadingPause(),
    )
    scope = FeatureScope(
        LessonWalkSettings(), {"Dialogues": LessonWalkNoteType(enabled=True)}
    )
    lesson = LessonReviewer("lesson_walk", scope)
    lesson.attach(ctx)
    marks = _Marks()
    marks.publish()
    switches = {name: _Switch(name) for name in ("voice_answer", "auto_flip")}
    for switch in switches.values():
        switch.publish()
    changes: list = []
    CardSteps.follow("test", lambda _card: changes.append(lesson._steps.side))
    page = FakePage(reviewer, web)
    space.__dict__.update(
        card=card,
        reviewer=reviewer,
        ctx=ctx,
        lesson=lesson,
        marks=marks,
        page=page,
        switches=switches,
        changes=changes,
        held=held,
        enters=enters,
        tips=tips,
        hooks=gui_hooks,
    )
    space.show = lambda: web._dynamic["lesson_walk"]["question"](card)
    space.back = lambda: (
        setattr(reviewer, "state", ANSWER),
        web._dynamic["lesson_walk"]["answer"](card),
    )
    yield space
    CardSteps.unfollow("test")
    marks.withdraw()
    for name in switches:
        CardSwitch.withdraw(name)
    LessonReviewer.detach(ctx, "lesson_walk")


class TestTheNoteTypesSettings:
    """Each value of Idea by Idea's settings changes what a card does."""

    @staticmethod
    def _set(env, **values) -> None:
        entry = LessonWalkNoteType(enabled=True, **values)
        env.lesson._scope = FeatureScope(LessonWalkSettings(), {"Dialogues": entry})

    @pytest.mark.parametrize(
        ("opening", "reps", "plays"),
        [
            ("always", 3, True),
            ("first", 0, True),
            ("first", 3, False),
            ("never", 0, False),
        ],
    )
    def test_whether_the_opening_plays(self, env, opening, reps, plays):
        self._set(env, opening=opening)
        env.card.reps = reps
        env.show()

        assert env.page.begin()["opening"] is plays

    @pytest.mark.parametrize(
        ("by", "final"), [("lowest", 1), ("average", 2), ("share", 3)]
    )
    def test_what_grades_the_card(self, env, by, final):
        """Name missed, Day and Time right (Good): Again, their average,
        7 of 12, or two of three right."""
        self._set(env, grade_by=by)
        env.marks.typed = lambda _card, expected, text, *, loose=False: MeasuredEase(
            3 if text else 1, float(bool(text)), GradeSource.TYPED
        )
        env.marks.share = lambda _card, share: MeasuredEase(
            1 if share < 0.6 else 3, share, GradeSource.CHOICE
        )
        env.show()
        env.page.begin()
        for text in ("", "Saturday", "7.30"):
            env.page.index = len(env.page.marks)
            env.page.box = text
            env.page.check()

        reply = env.page.send("finish")

        assert reply["card"]["by"] == by
        assert env.ctx.ease.decide(env.card, 4, ease_max=4).final == final

    def test_a_share_that_nothing_grades_says_why(self, env):
        self._set(env, grade_by="share")
        env.marks.share = lambda _card, _share: None
        env.show()
        env.page.begin()
        for index in range(len(IDEAS)):
            env.page.index = index
            env.page.check()
        env.back()

        (status,) = env.ctx.ease.describe_all(env.card)
        assert not status.applies and "Answer Grading is off" in status.reason

    def test_the_page_counts_by_the_shares_that_are_set(self, env):
        self._set(env, short_share=0.4)
        env.show()

        assert env.page.begin()["tuning"] == {"short": 0.4}


class TestWhichCards:
    def test_a_marked_template_of_its_note_type_is_claimed(self, env):
        assert env.ctx.answers.askers.asker_of(env.card) == "lesson_walk"
        assert CardSteps.of(env.card) is not None

    @pytest.mark.parametrize(
        "change", [{"note_type": "Basic"}, {"front": "<div>{{Front}}</div>"}]
    )
    def test_any_other_card_is_left_alone(self, env, change):
        env.__dict__.update(change)
        env.show()

        assert env.ctx.answers.askers.asker_of(env.card) is None
        assert CardSteps.of(env.card) is None
        assert env.page.begin()["ok"] is False


class TestBeginning:
    def test_the_page_learns_the_switches_and_starts_with_no_marks(self, env):
        env.show()
        env.switches["auto_flip"].on = True

        assert env.page.begin() == {
            "ok": True,
            "voice": False,
            "auto": True,
            "teacher": False,
            "opening": True,
            "tuning": {},
            "marks": [],
        }

    def test_drawn_again_in_the_same_showing_it_gets_its_marks_back(self, env):
        env.show()
        env.page.begin()
        env.page.play_and_ask()
        env.page.box = "Harlow"
        env.page.check()

        env.show()

        assert [m["index"] for m in env.page.begin()["marks"]] == [0]

    def test_shown_again_or_undone_it_starts_over(self, env):
        env.show()
        env.page.begin()
        env.page.box = "Harlow"
        env.page.check()
        env.hooks.reviewer_did_answer_card.fire(env.reviewer, env.card, 3)

        env.show()  # an Undo shows the very same showing

        assert env.page.begin()["marks"] == []

    def _half_way(self, env):
        env.show()
        env.page.begin()
        env.page.box = "Harlow"
        env.page.check()
        env.hooks.reviewer_will_end.fire()

    def test_left_for_the_deck_list_it_goes_on_when_it_comes_back(self, env):
        self._half_way(env)
        assert env.lesson.walk_of(env.card) is None and env.changes[-1] is None

        env.show()

        assert [m["index"] for m in env.page.begin()["marks"]] == [0]
        env.back()
        assert env.lesson._grader.grade(env.card, 3) == 1, "the other ideas were missed"

    def test_so_it_does_after_another_card(self, env):
        self._half_way(env)
        env.card.id = 8
        env.show()
        assert env.page.begin()["marks"] == []
        env.card.id = 7

        env.show()

        assert len(env.page.begin()["marks"]) == 1

    def test_in_another_showing_it_starts_over(self, env):
        self._half_way(env)
        env.card.reps += 1

        env.show()

        assert env.page.begin()["marks"] == []

    def test_turned_over_and_then_left_it_is_over(self, env):
        env.show()
        env.page.begin()
        env.page.box = "Harlow"
        env.page.check()
        env.back()
        env.hooks.reviewer_will_end.fire()

        env.reviewer.state = QUESTION
        env.show()

        assert env.page.begin()["marks"] == []

    def test_only_the_last_few_are_kept(self, env):
        for card_id in range(20, 20 + MOST_LEFT + 1):
            env.card.id = card_id
            self._half_way(env)

        assert [showing[0] for showing in env.lesson._left] == list(
            range(21, 21 + MOST_LEFT)
        )

    def test_ideas_that_cannot_be_read_are_refused(self, env):
        env.show()
        env.page.ideas = [{"answer": 7}]

        assert env.page.begin()["ok"] is False

    def test_switched_on_over_a_card_already_on_screen(self, env):
        assert env.page.begin()["ok"]  # no question hook was heard


class TestWhoseMessagesItTakes:
    def test_only_the_live_reviewers_for_its_own_card(self, env):
        env.show()
        env.page.begin()

        assert env.page.send("ask", context=object(), index=0)["ok"] is False
        assert env.page.send("ask", card_id=8, index=0)["ok"] is False
        assert env.changes == []

    @pytest.mark.parametrize("index", [None, -1, 3, "x", True])
    def test_an_idea_it_does_not_have_is_refused(self, env, index):
        env.show()
        env.page.begin()

        for op in ("ask", "shown", "answer"):
            assert env.page.send(op, index=index)["ok"] is False

    def test_on_the_back_nothing_is_asked_or_answered(self, env):
        env.show()
        env.page.begin()
        env.back()

        for op in ("ask", "shown", "away", "answer"):
            assert env.page.send(op, index=0)["ok"] is False


class TestAnswering:
    def test_typed_the_page_says_right_and_the_grader_grades(self, env):
        env.show()
        env.page.begin()
        env.page.index = 1
        env.page.box = "Sat"

        mark = env.page.check()["mark"]

        assert mark == {
            "index": 1,
            "right": True,
            "heard": "Sat",
            "option": None,
            "ease": 3,
            "grade": "Good",
            "percent": 100,
            "spoken": False,
        }
        assert env.marks.asked == [(("Saturday", "Sat"), "Sat", False)]

    def test_picked_it_is_compared_here(self, env):
        env.page.ideas = _PICKS
        env.show()
        env.page.begin()
        env.page.pick = 0

        mark = env.page.check()["mark"]

        assert (mark["right"], mark["option"], mark["heard"]) == (False, 0, "TRUE")
        assert env.marks.asked == [(False, 4000)]

    def test_nothing_picked_in_time_is_a_wrong_pick(self, env):
        env.page.ideas = _PICKS
        env.show()
        env.page.begin()

        mark = env.page.check(expired=True)["mark"]

        assert (mark["right"], mark["option"], mark["ease"]) == (False, None, 1)

    def test_with_no_grader_it_is_right_or_wrong_and_ungraded(self, env):
        env.marks.withdraw()
        env.show()
        env.page.begin()
        env.page.box = "Harlow"

        mark = env.page.check()["mark"]

        assert (mark["right"], mark["ease"], mark["grade"]) == (True, None, "")

    @pytest.mark.parametrize(
        ("right", "loose", "ease"),
        [(False, False, 1), (True, False, 3), (False, True, 3)],
    )
    def test_a_wrong_word_is_again_however_many_letters_match(
        self, env, right, loose, ease
    ):
        # A sentence written down is graded by its share, right or not.
        env.page.ideas = [{"label": "Name", "answer": "KeyError", "loose": loose}]
        env.show()
        env.page.begin()

        said = env.page.send("answer", index=0, text="KeyErr", right=right)

        assert said["mark"]["ease"] == ease
        env.back()
        assert env.lesson._grader.grade(env.card, 3) == ease, "the log says the same"

    def test_an_answered_idea_is_locked(self, env):
        env.show()
        env.page.begin()
        env.page.check()

        again = env.page.send("answer", index=0, text="Harlow", right=True)

        assert again["ok"] is False and len(env.marks.asked) == 1
        assert env.page.send("ask", index=0)["ok"] is False


class TestTheSteps:
    def test_asked_answered_shown_and_away(self, env):
        env.show()
        env.page.begin()
        env.page.play_and_ask()
        env.page.check()
        env.page.send("away")
        env.page.send("shown", index=0)

        assert env.changes == [QUESTION, None, ANSWER, None, ANSWER]

    def test_what_answers_an_idea_is_declared_as_a_card_declares_it(self, env):
        env.show()
        env.page.begin()
        env.page.index = 1
        env.page.play_and_ask()
        assert env.ctx.answers.accepted.of(7) == ("Saturday", "Sat")
        assert env.ctx.voice.expected(7) is None

        env.page.ideas = _PICKS
        env.page.begin()
        env.page.index = 0
        env.page.play_and_ask()
        assert env.ctx.voice.expected(7).options == ("TRUE", "FALSE", "NOT GIVEN")
        assert env.ctx.answers.accepted.of(7) == ("TRUE", "FALSE", "NOT GIVEN")
        assert CardSteps.of(env.card).context == "Rain runs off the roads."

    def test_an_option_said_aloud_is_compared_and_graded_as_a_pick(self, env):
        env.page.ideas = _PICKS
        env.show()
        env.page.begin()
        env.page.play_and_ask()

        CardSteps.of(env.card).go_on(SpokenStep("two", picked=1))

        assert env.page.marks[0]["right"] and env.page.marks[0]["heard"] == "two"
        assert env.marks.asked[0][0] is True
        assert CardSteps.of(env.card).aloud

    @pytest.mark.parametrize("said", ["I don't know.", "không biết", "zero"])
    def test_not_knowing_said_at_a_pick_is_no_answer(self, env, said):
        env.page.ideas = _PICKS
        env.show()
        env.page.begin()
        env.page.play_and_ask()

        CardSteps.of(env.card).go_on(SpokenStep(said))

        mark = env.page.marks[0]
        assert (mark["heard"], mark["option"], mark["right"]) == ("", None, False)

    def test_a_value_and_an_order_are_right_or_wrong_however_close(self, env):
        env.page.ideas = _KEYED
        env.show()
        env.page.begin()
        env.page.play_and_ask()
        assert env.ctx.voice.expected(7).kind == "number"

        CardSteps.of(env.card).go_on(SpokenStep("zero point eight three"))

        assert env.page.marks[0]["heard"] == "0.83" and not env.page.marks[0]["right"]
        env.page.index = 1
        env.page.play_and_ask()
        assert env.ctx.voice.expected(7).kind == "order"

        CardSteps.of(env.card).go_on(SpokenStep("two one"))

        assert env.page.marks[1]["heard"] == "2 1" and env.page.marks[1]["right"]
        assert [right for right, _took in env.marks.asked] == [False, True]
        assert '"Open it, then Read it", right' in CardSteps.progress_of(env.card)

    def test_a_value_typed_is_graded_as_a_pick_too(self, env):
        env.page.ideas = _KEYED
        env.show()
        env.page.begin()

        said = env.page.send("answer", index=0, text="0.83", right=False)

        assert said["mark"]["grade"] == "Again"
        assert env.marks.asked == [(False, 0)]

    def test_an_idea_answered_by_hand_was_not_answered_aloud(self, env):
        env.show()
        env.page.begin()
        env.page.play_and_ask()
        env.page.check()

        assert not CardSteps.of(env.card).aloud

    def test_the_assistant_is_told_where_the_learner_is(self, env):
        assert CardSteps.progress_of(env.card) == ""

        env.show()
        env.page.begin()
        env.page.play_and_ask()
        env.page.check()
        env.page.index = 1
        env.page.play_and_ask()
        told = CardSteps.progress_of(env.card).splitlines()

        assert len(told) == 4 and told[1].startswith("1. Name: ")
        assert told[2] == "2. Day (on the screen now): not answered"

    def test_with_words_in_its_box_it_is_timed_and_nobody_listens(self, env):
        env.show()
        env.page.begin()
        env.switches["voice_answer"].on = True
        steps = CardSteps.of(env.card)

        reply = env.page.send("ask", index=0, typed=True)
        assert steps.side == QUESTION and steps.timed_only
        assert reply["by"] == ""

        assert env.page.send("ask", index=0)["by"] == "voice"
        assert not steps.timed_only

    def test_the_record_key_asks_the_first_idea_that_waits(self, env):
        env.show()
        env.page.begin()
        env.page.check()

        CardSteps.of(env.card).ask_now()

        assert env.changes[-1] == QUESTION
        assert env.ctx.answers.accepted.of(7) == ("Saturday", "Sat")

    def test_the_microphone_is_told_with_whether_it_is_for_saying_it_again(self, env):
        env.show()
        env.page.begin()
        env.page.play_and_ask()
        steps = CardSteps.of(env.card)
        steps.listening()
        steps.listening(again=True)

        assert env.page.told == [
            {"type": "listening", "index": 0},
            {"type": "again", "index": 0},
        ]


class TestTheSwitches:
    def test_each_is_the_features_own(self, env):
        env.show()
        env.page.begin()

        assert env.page.send("switch", what="voice", on=True) == {
            "ok": True,
            "voice": True,
            "auto": False,
        }
        assert env.switches["voice_answer"].on
        env.page.send("switch", what="voice", on=False)
        assert not env.switches["voice_answer"].on

    def test_a_feature_that_is_off_altogether_says_where_to_turn_it_on(self, env):
        env.show()
        env.page.begin()
        CardSwitch.withdraw("auto_flip")

        reply = env.page.send("switch", what="auto", on=True)

        assert reply == {"ok": False, "voice": False, "auto": False}
        assert "Auto Flip is off" in env.tips[0]

    def test_no_other_switch_is_taken(self, env):
        env.show()
        env.page.begin()

        assert env.page.send("switch", what="grading_status", on=True)["ok"] is False


class TestTheKeyboard:
    def test_enter_is_the_pages_while_the_lesson_runs(self, env):
        passed: list = []
        press = env.enters["lesson_walk"]
        env.show()
        press(env.reviewer, lambda: passed.append("before"))
        env.page.begin()
        press(env.reviewer, lambda: passed.append("during"))
        env.back()
        press(env.reviewer, lambda: passed.append("after"))

        assert passed == ["before", "after"]
        assert env.page.types() == ["enter"]

    def test_the_box_has_ankis_typing_keys_until_the_card_turns(self, env):
        env.show()
        env.page.begin()
        env.held.clear()

        env.page.send("focus", held=True)
        env.page.send("focus", context=object(), held=True)
        assert env.held == [True]
        env.back()

        assert env.held == [True, False]
        assert env.page.send("typing")["ok"] is False


class TestTheEnd:
    def test_the_line_and_the_lowest_ideas_grade(self, env):
        env.show()
        env.page.begin()
        for index, text in enumerate(("Harlow", "Sat", "7.30")):
            env.page.index, env.page.box = index, text
            env.page.check()

        assert env.page.send("finish")["line"] == (
            "Name Good · Day Good · Time Good → Good"
        )
        env.back()
        decision = env.ctx.ease.decide(env.card, 1, ease_max=4)
        assert decision.final == 3 and decision.graded.source is GradeSource.TYPED
        (status,) = env.ctx.ease.describe_all(env.card)
        assert (status.label, status.name) == ("Lesson", "Idea by Idea")
        assert "“Name”" in status.reason

    def test_nothing_graded_the_press_stands(self, env):
        env.marks.withdraw()
        env.show()
        env.page.begin()
        env.page.check()
        env.back()

        assert env.ctx.ease.decide(env.card, 2, ease_max=4).final == 2
        (status,) = env.ctx.ease.describe_all(env.card)
        assert not status.applies

    @pytest.mark.parametrize("spoken", [True, False])
    def test_right_throughout_only_when_every_idea_was_said_right(self, env, spoken):
        env.show()
        env.page.begin()
        for index in range(len(IDEAS)):
            env.page.index = index
            env.page.play_and_ask()
            if spoken or index < 2:
                CardSteps.of(env.card).go_on(SpokenStep("it", right=True))
            else:
                env.page.box = "7.30"
                env.page.check()
        assert CardSteps.all_right(env.card) is None
        env.back()

        assert CardSteps.all_right(env.card) is spoken


class TestACardTheLearnerGrades:
    """A film scene: several exercises on the same lines, dozens of them, graded by hand."""

    @staticmethod
    def _begin(env, exercise="say", ideas=IDEAS):
        return env.page.send("begin", ideas=ideas, exercise=exercise, grade="learner")

    def test_its_ideas_are_judged_and_the_press_stands(self, env):
        env.show()
        self._begin(env)
        env.page.box = "Nam"
        env.page.check()
        env.back()

        assert env.page.marks[0]["right"] is False
        assert env.ctx.ease.decide(env.card, 3, ease_max=4).final == 3
        (status,) = env.ctx.ease.describe_all(env.card)
        assert not status.applies and "You grade this card" in status.reason

    def test_a_timer_is_told_from_the_start_never_to_grade_it(self, env):
        left = []
        runtime = types.SimpleNamespace(leave_grade=left.append)
        services.provide("auto_flip.runtime", runtime)
        env.show()
        self._begin(env)
        told = list(left)
        env.back()
        services.revoke("auto_flip.runtime")

        assert told == [7] and set(left) == {7}

    def test_what_asked_nothing_is_only_timed_once_it_has_played(self, env):
        env.show()
        self._begin(env, "read", ideas=[])
        assert env.page.send("ask") == {"ok": True, "by": ""}
        steps = CardSteps.of(env.card)
        assert (steps.side, steps.timed_only) == (QUESTION, True)
        env.page._on_expire = lambda _message: None  # it would turn the card over

        steps.go_on()

        assert env.page.told[-1] == {
            "type": "expire",
            "index": None,
            "listened": False,
        }
        assert steps.side is None and not steps.timed_only

    def test_played_again_that_time_stops(self, env):
        env.show()
        self._begin(env, "read", ideas=[])
        env.page.send("ask")

        env.page.send("away")

        steps = CardSteps.of(env.card)
        assert steps.side is None and not steps.timed_only

    def test_a_mark_names_its_exercise(self, env):
        env.show()
        self._begin(env, "say")
        env.page._on_mark = lambda _message: None
        env.page.play_and_ask()
        CardSteps.of(env.card).go_on(SpokenStep("Harlow", right=True))

        assert env.page.told[-1]["exercise"] == "say"

    def test_the_recording_of_an_answer_goes_to_whoever_measures_one(self, env):
        measured: list = []
        services.provide(
            MEASURER,
            types.SimpleNamespace(
                measure=lambda card, index, take: measured.append((card, index, take))
            ),
        )
        env.show()
        self._begin(env, "say")
        env.page._on_mark = lambda _message: None
        env.page.play_and_ask()
        CardSteps.of(env.card).go_on(SpokenStep("Harlow", right=True, take=b"RIFF"))
        services.revoke(MEASURER)

        assert measured == [(env.card, 0, b"RIFF")]
        assert env.page.told[-1]["type"] == "mark", "it is marked before it is measured"

    def test_the_film_waits_while_something_is_read_over_it(self, env):
        env.show()
        self._begin(env, "read", ideas=[])
        env.ctx.reading.hold("panel", 7)

        assert env.page.told[-1] == {"type": "pause", "on": True}

    def test_however_well_it_went_a_voice_does_not_move_on_from_its_back(self, env):
        env.show()
        self._begin(env, ideas=IDEAS[:1])
        env.page.play_and_ask()
        CardSteps.of(env.card).go_on(SpokenStep("Harlow", right=True))
        env.back()

        assert CardSteps.all_right(env.card) is False

    def test_while_nothing_is_asked_enter_shows_the_answer_as_ever(self, env):
        env.show()
        self._begin(env)
        assert self._begin(env, "read", ideas=[])["ok"]
        pressed = []

        env.enters["lesson_walk"](env.reviewer, lambda: pressed.append("anki"))

        assert pressed == ["anki"]
        assert env.page.play_and_ask()["ok"] is False

    def test_the_record_key_asks_the_line_on_screen(self, env):
        env.show()
        self._begin(env)
        env.page.send("away", index=2)

        CardSteps.of(env.card).ask_now()

        assert env.lesson._steps._index == 2

    def test_a_line_said_in_one_exercise_was_not_said_in_another(self, env):
        env.show()
        self._begin(env, "say")
        env.page.play_and_ask()
        CardSteps.of(env.card).go_on(SpokenStep("Harlow", right=True))
        self._begin(env, "write")
        env.page.box = "Harlow"
        env.page.check()

        assert not CardSteps.of(env.card).aloud


class TestStopping:
    def test_nothing_is_left_behind(self, env):
        env.show()
        env.page.begin()
        LessonReviewer.detach(env.ctx, "lesson_walk")

        assert env.ctx.answers.askers.asker_of(env.card) is None
        assert CardSteps.of(env.card) is None
        assert env.page.send("ask", index=0) is None
        assert not env.ctx.ease.has_transformers() and env.enters == {}
        assert env.ctx.reading._subscribers == []
        assert env.hooks.reviewer_did_answer_card.count() == 0
        LessonReviewer.detach(env.ctx, "lesson_walk")  # harmless twice
