"""What each card on screen was measured at, until it is answered (ADR-094)."""

from __future__ import annotations

from omnia.core.reviewer.answer_events import CHOICE, AnswerEvent
from omnia.core.reviewer.ease_pipeline import GradeSource
from omnia.plugins.grading.answer_grading.staging import StagedGrades

_PICK = AnswerEvent(1, CHOICE, 1, 1, 900)


class TestStagedGrades:
    def test_nothing_staged_takes_nothing(self):
        staged = StagedGrades()

        assert staged.take(1, apply=True) is None and not staged

    def test_a_typed_grade_carries_its_accuracy(self):
        staged = StagedGrades()
        staged.stage_typed(1, 3, 0.82)

        graded = staged.take(1, apply=False)

        assert graded == 3 and graded.score == 0.82
        assert graded.source is GradeSource.TYPED
        assert staged.ratio(1) == 0.82

    def test_a_band_switched_off_stages_no_grade_but_keeps_the_accuracy(self):
        staged = StagedGrades()
        staged.stage_typed(1, None, 0.5)

        assert staged.take(1, apply=False) is None
        assert staged.ratio(1) == 0.5

    def test_a_choice_wins_over_the_box(self):
        staged = StagedGrades()
        staged.stage_typed(1, 4, 1.0)
        staged.stage_choice(1, 1, 0.0, _PICK)

        graded = staged.take(1, apply=False)

        assert graded == 1 and graded.source is GradeSource.CHOICE

    def test_chose_keeps_typing_out(self):
        staged = StagedGrades()
        staged.stage_choice(1, 3, 1.0, _PICK)

        assert staged.event(1) == _PICK and staged.event(2) is None
        assert staged.chose(1) is True
        assert staged.chose(2) is False
        assert staged.ratio(1) is None

    def test_a_preview_peeks_and_the_answer_consumes(self):
        staged = StagedGrades()
        staged.stage_choice(1, 3, 1.0, _PICK)

        assert staged.take(1, apply=False) == 3
        assert staged.take(1, apply=True) == 3
        assert staged.take(1, apply=True) is None
        assert not staged.chose(1)

    def test_forget_one_card_or_all(self):
        staged = StagedGrades()
        staged.stage_typed(1, 3, 1.0)
        staged.stage_typed(2, 3, 1.0)

        staged.forget(1)
        assert staged.take(1, apply=False) is None and staged
        staged.forget()
        assert not staged
