"""The given-answer seam: a consumer finds the grader by name only while it is offered."""

from __future__ import annotations

from omnia.core.components import services
from omnia.core.reviewer.ease_pipeline import (
    ANSWER_MARKS,
    AnswerMarks,
    GradeSource,
    MeasuredEase,
)


class FakeMarks(AnswerMarks):
    """Good for the expected words or a right pick, else Again."""

    def typed(self, card, expected, text, *, loose=False):
        right = text in expected
        return MeasuredEase(3 if right else 1, float(right), GradeSource.TYPED)

    def choice(self, card, right, elapsed_ms):
        return MeasuredEase(3 if right else 1, float(right), GradeSource.CHOICE)


class TestTheService:
    def test_nothing_offered_reads_none(self):
        assert AnswerMarks.lookup() is None

    def test_a_consumer_finds_the_grader_while_it_is_offered(self):
        marks = FakeMarks()
        marks.publish()
        try:
            assert services.lookup(ANSWER_MARKS) is marks
            assert AnswerMarks.lookup() is marks
        finally:
            marks.withdraw()

        assert AnswerMarks.lookup() is None

    def test_withdrawing_an_old_grader_leaves_the_new_one(self):
        old, new = FakeMarks(), FakeMarks()
        old.publish()
        new.publish()

        old.withdraw()

        assert AnswerMarks.lookup() is new
        new.withdraw()

    def test_something_else_under_the_name_is_no_grader(self):
        services.provide(ANSWER_MARKS, object())
        try:
            assert AnswerMarks.lookup() is None
        finally:
            services.revoke(ANSWER_MARKS)
