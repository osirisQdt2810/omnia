"""A whole lesson card with the real Auto Flip and Voice Answer beside Answer Grading: idea after
idea is asked, answered, shown and followed by the next, then the card turns and is graded.
"""

from __future__ import annotations

import types

import pytest

from omnia.core.intelligence.speech.listening.turn import SPEECH_STARTED, TURN_ENDED
from omnia.core.reviewer.ease_pipeline import (
    AnswerMarks,
    GradeSource,
    MeasuredEase,
)
from omnia.core.reviewer.reading_pause import ReadingPause
from omnia.core.system import anki_compat
from omnia.plugins.reviewing.voice_answer.listening.moving_on.listener import (
    MEDIA_GRACE_MS,
)
from omnia.plugins.samples.sample.scope import FeatureScope
from omnia.plugins.samples.sample.shared_features.lesson_walk.config import (
    LessonWalkNoteType,
    LessonWalkSettings,
)
from omnia.plugins.samples.sample.shared_features.lesson_walk.reviewer import (
    LessonReviewer,
)
from tests.plugins.reviewing.voice_answer.test_hands_free_review import (
    ANSWER_DELAY_MS,
    review,
)
from tests.plugins.reviewing.voice_answer.voice_fakes import SETTLE_MS
from tests.plugins.samples.sample.shared_features.lesson_walk.reviewer.lesson_fakes import (
    FakePage,
)

__all__ = ["review"]

#: Auto Flip's question delay in the shared review.
QUESTION_DELAY_MS = 3000


class _Marks(AnswerMarks):
    """Good for an accepted answer, else Again."""

    def typed(self, card, expected, text, *, loose=False):
        right = text in expected
        return MeasuredEase(3 if right else 1, float(right), GradeSource.TYPED)

    def choice(self, card, right, elapsed_ms):
        return MeasuredEase(3 if right else 1, float(right), GradeSource.CHOICE)


@pytest.fixture
def lesson(review, monkeypatch):
    voice = review.voice
    controller = voice._controller
    monkeypatch.setattr(anki_compat, "card_note_type_name", lambda _c: "Dialogues")
    monkeypatch.setattr(
        anki_compat,
        "card_template_sources",
        lambda card: ("<div data-omnia-walk>" if card.id == 1 else "", ""),
    )
    web = controller._voice_input._web
    ctx = types.SimpleNamespace(
        web=web,
        ease=review.rev.ease,
        voice=controller._voice_input,
        answers=types.SimpleNamespace(
            askers=voice._askers, accepted=controller.card._accepted
        ),
        reading=review.reading,
    )
    scope = FeatureScope(
        LessonWalkSettings(), {"Dialogues": LessonWalkNoteType(enabled=True)}
    )
    LessonReviewer("lesson_walk", scope).attach(ctx)
    marks = _Marks()
    marks.publish()
    page = FakePage(review.rev, web)
    # The reviewer shows card 1; the injector's own hook then runs the feature's question side.
    review.rev.next()
    web._dynamic["lesson_walk"]["question"](review.rev.card)
    show = review.rev._showAnswer

    def show_answer() -> None:
        review.rev.state = "answer"
        web._dynamic["lesson_walk"]["answer"](review.rev.card)
        show()

    monkeypatch.setattr(review.rev, "_showAnswer", show_answer)
    page.begin()
    yield types.SimpleNamespace(
        page=page, rev=review.rev, listener=review.listener, stt=review.stt, ctx=ctx
    )
    marks.withdraw()
    LessonReviewer.detach(ctx, "lesson_walk")


def _off(name: str):
    """Switch Voice Answer or Auto Flip off for the card, without storing it."""
    from omnia.core.components.config.note_types import CardSwitch

    CardSwitch.of(name)._settings.enabled_on = lambda _card: False


def _say(lesson, words: str) -> None:
    lesson.rev.fire(SETTLE_MS)
    lesson.stt.text = words
    lesson.listener.emit(SPEECH_STARTED, 400)
    lesson.listener.emit(TURN_ENDED, 1500)


class TestByTimeAlone:
    def test_each_ideas_box_is_judged_as_its_time_ends_and_the_lowest_decides(
        self, lesson
    ):
        _off("voice_answer")
        page, rev = lesson.page, lesson.rev
        for typed in ("Harlow", "Sat", ""):
            if page.marks:
                assert page.index == len(page.marks)
            else:
                page.play_and_ask()
            page.box = typed
            rev.fire(QUESTION_DELAY_MS)
            assert page.marks[page.index]["heard"] == typed
            assert rev.state == "question"
            if page.index < 2:
                rev.fire(ANSWER_DELAY_MS)

        rev.fire(ANSWER_DELAY_MS)  # the last answer: the card turns over
        assert page.line == "Name Good · Day Good · Time Again → Again"
        assert rev.state == "answer" and rev.graded == []

        rev.fire(ANSWER_DELAY_MS)  # and its own back is timed as any card's
        assert rev.graded == [(1, 1)]
        assert rev.card.id == 2

    def test_the_seconds_left_are_told_and_cleared(self, lesson):
        _off("voice_answer")
        lesson.page.play_and_ask()
        lesson.rev.fire(1000)

        ticks = [m["seconds"] for m in lesson.page.told if m["type"] == "tick"]
        assert ticks == [3, 2]
        lesson.page.box = "Harlow"
        lesson.page.check()
        ticks = [m["seconds"] for m in lesson.page.told if m["type"] == "tick"]
        assert ticks == [3, 2, 0, 3]  # stopped, then the answer's own delay


@pytest.mark.parametrize(
    "review",
    [{"move_on_when_right": True, "done_enabled": False}],
    indirect=True,
)
class TestByVoiceAlone:
    def test_said_right_throughout_it_runs_to_the_next_card(self, lesson):
        _off("auto_flip")
        page, rev = lesson.page, lesson.rev
        page.play_and_ask()
        for words in ("Harlow", "Saturday", "half past seven"):
            _say(lesson, words)
            rev.fire(MEDIA_GRACE_MS)

        assert [m["right"] for m in page.marks.values()] == [True] * 3
        assert rev.state == "answer"
        rev.fire(MEDIA_GRACE_MS)
        ((card, ease),) = rev.graded
        assert card == 1 and ease >= 3

    def test_one_wrong_waits_there_and_the_card_is_graded_at_it(self, lesson):
        _off("auto_flip")
        page, rev = lesson.page, lesson.rev
        page.play_and_ask()
        _say(lesson, "Harlow")
        rev.fire(MEDIA_GRACE_MS)
        _say(lesson, "Monday")

        assert not page.marks[1]["right"] and page.index == 1
        page.next()  # by hand
        _say(lesson, "half past seven")
        rev.fire(MEDIA_GRACE_MS)
        assert rev.state == "answer" and not rev.live(MEDIA_GRACE_MS)

        rev._answerCard(3)
        assert rev.graded == [(1, page.marks[1]["ease"])]


class TestBothOn:
    def test_the_first_one_done_turns_and_the_other_starts_afresh(self, lesson):
        page, rev = lesson.page, lesson.rev
        page.play_and_ask()
        assert rev.live(QUESTION_DELAY_MS)  # not held while the microphone opens
        _say(lesson, "Harlow")
        assert page.marks[0]["right"] and "expire" not in page.types()

        rev.fire(
            ANSWER_DELAY_MS
        )  # one timer alone: the answer's (the question's stopped)
        assert page.index == 1
        rev.fire(SETTLE_MS)
        lesson.listener.emit(SPEECH_STARTED, 400)
        rev.fire(QUESTION_DELAY_MS)  # time is up while the learner still speaks

        assert page.marks[1]["heard"] == "" and not page.marks[1]["right"]
        assert not lesson.listener.listening


class TestReadOverTheCard:
    def test_the_page_pauses_and_the_idea_is_timed_again(self, lesson):
        _off("voice_answer")
        lesson.page.play_and_ask()
        reading: ReadingPause = lesson.ctx.reading

        reading.hold("panel", 1)
        assert lesson.page.told[-1] == {"type": "pause", "on": True}
        assert not lesson.rev.live(QUESTION_DELAY_MS)

        reading.release("panel")
        assert {"type": "pause", "on": False} in lesson.page.told
        assert lesson.rev.live(QUESTION_DELAY_MS)


class TestTurnedOverEarly:
    def test_what_was_not_answered_counts_as_again_and_nothing_listens_on(self, lesson):
        page, rev = lesson.page, lesson.rev
        page.play_and_ask()
        page.box = "Harlow"
        page.check()
        page.next()
        rev.fire(SETTLE_MS)
        assert lesson.listener.listening

        rev._showAnswer()  # the learner presses Show Answer

        assert not lesson.listener.listening
        reply = (
            page.begin()
        )  # the back is drawn: the marks and the line, and nothing starts
        assert reply["line"] == "Name Good · Day Again · Time Again → Again"
        assert [mark["index"] for mark in reply["marks"]] == [0]
        assert not lesson.listener.listening
        rev._answerCard(3)
        assert rev.graded == [(1, 1)]
