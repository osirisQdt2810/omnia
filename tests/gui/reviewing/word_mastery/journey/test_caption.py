"""What the journey preview says of a review, of the answer before it, and why (journey.caption)."""

from __future__ import annotations

from dataclasses import replace

import pytest

from omnia.core.language import i18n
from omnia.gui.reviewing.word_mastery.journey.caption import StepCaption
from omnia.gui.reviewing.word_mastery.journey.fsrs import Grade
from omnia.gui.reviewing.word_mastery.journey.scheduler import SimulatedCard
from omnia.gui.reviewing.word_mastery.journey.simulation import JourneyStep, Reason
from omnia.plugins.reviewing.word_mastery.quiz import HintStyle
from omnia.plugins.reviewing.word_mastery.stages.forms import AnswerForm, FormPolicy
from omnia.plugins.reviewing.word_mastery.stages.plan import ShowPlan
from omnia.plugins.reviewing.word_mastery.stages.template_spec import (
    SwapPair,
    TemplateSpec,
)

_SPEC = TemplateSpec("Card 2", answer_field="Front")
_CAPTION = StepCaption(FormPolicy(), {"fill_blanks": "Fill blanks"})


def _step(form=AnswerForm.CUE, reason=Reason.SHORT_MEMORY, spec=_SPEC, **plan):
    shown = ShowPlan(1, 2, spec, form, **plan)
    return JourneyStep(
        review=3,
        day=2,
        stability=2.3065,
        recall=0.9095,
        level=form or AnswerForm.TYPE,
        reason=reason,
        plan=shown,
        card=SimulatedCard(),
    )


class TestTheLine:
    def test_a_cue_with_its_hint_and_both_sides_as_written(self):
        line = _CAPTION.line(_step(hint=HintStyle.FILL_BLANKS))

        assert line == (
            "Review 3 · day 2 · S = 2.3 d · R = 91 % · Form: cue (Fill blanks)"
            " · Front: as written · Back: as written"
        )

    def test_a_new_card_and_a_swapped_front(self):
        step = replace(
            _step(AnswerForm.TYPE, front_swap=SwapPair("Back", "Example 1")), review=1
        )

        line = _CAPTION.line(step)

        assert "Review 1 · day 2 · a new card · Form: type" in line
        assert "Front: Back → Example 1" in line

    def test_a_self_asking_card_has_no_form(self):
        spec = TemplateSpec("Recall")
        step = _step(None, Reason.TYPE, spec, back_swap=SwapPair("A1", "A2"))

        line = _CAPTION.line(step)

        assert "Form: none, the card asks itself" in line and "Back: A1 → A2" in line

    def test_a_secure_card_says_so(self):
        line = _CAPTION.line(replace(_step(AnswerForm.TYPE), secure=True))

        assert line.endswith(" · Back: as written · secure")

    def test_in_vietnamese(self):
        i18n.set_language("vi")  # the suite puts the default back after each test

        line = _CAPTION.line(_step(AnswerForm.TYPE))

        assert (
            line.startswith("Lượt ôn 3 · ngày 2 · S = 2.3 ngày") and "Dạng: gõ" in line
        )


class TestWhy:
    @pytest.mark.parametrize(
        ("reason", "form", "said"),
        [
            (Reason.NEW, AnswerForm.CHOICE, "A new card → choice"),
            (
                Reason.LEARNING,
                AnswerForm.CHOICE,
                "Still in its learning steps → choice",
            ),
            (Reason.LOW_RECALL, AnswerForm.CHOICE, "R < 70 % → choice"),
            (Reason.SHORT_MEMORY, AnswerForm.CUE, "S < 7 days → cue"),
            (Reason.LOW_FOR_TYPE, AnswerForm.CUE, "R < 85 % → cue"),
            (Reason.TYPE, AnswerForm.TYPE, "R ≥ 85 % and S ≥ 7 days → type"),
            (
                Reason.RELEARNING,
                AnswerForm.CHOICE,
                "Relearning after a lapse → choice",
            ),
            (
                Reason.HELD,
                AnswerForm.TYPE,
                "Kept at type: only Again lowers the form",
            ),
        ],
    )
    def test_each_reason_quotes_the_threshold_it_comes_from(self, reason, form, said):
        assert _CAPTION.why(_step(form, reason)) == said

    def test_a_self_asking_card_names_its_level(self):
        spec = TemplateSpec("Recall")

        at_type = _CAPTION.why(_step(None, Reason.TYPE, spec))

        assert at_type == "R ≥ 85 % and S ≥ 7 days → the type level"


class TestWhatHappened:
    @pytest.mark.parametrize(
        ("grade", "before", "now", "said"),
        [
            (
                Grade.AGAIN,
                AnswerForm.TYPE,
                AnswerForm.CHOICE,
                "Again → S = 2.3 d → back to choice",
            ),
            (
                Grade.GOOD,
                AnswerForm.CHOICE,
                AnswerForm.CUE,
                "Good → S = 2.3 d → up to cue",
            ),
            (
                Grade.HARD,
                AnswerForm.CUE,
                AnswerForm.CUE,
                "Hard → S = 2.3 d → stays at cue",
            ),
        ],
    )
    def test_the_grade_the_memory_left_and_where_the_form_went(
        self, grade, before, now, said
    ):
        step = replace(_step(now), answered=grade, before=before)

        assert _CAPTION.happened(step) == said

    def test_nothing_at_the_first_review(self):
        assert _CAPTION.happened(_step()) == ""


class TestTheGrades:
    def test_each_is_named_as_anki_names_it(self):
        assert [StepCaption.grade(g) for g in Grade] == [
            "Again",
            "Hard",
            "Good",
            "Easy",
        ]

    @pytest.mark.parametrize(
        ("minutes", "said"),
        [
            (1.0, "1m"),
            (5.5, "6m"),
            (90.0, "1.5h"),
            (2 * 1440.0, "2d"),
            (45 * 1440.0, "1.5mo"),
            (730 * 1440.0, "2y"),
        ],
    )
    def test_a_wait_is_written_as_anki_writes_it(self, minutes, said):
        assert StepCaption.wait(minutes) == said

    def test_in_vietnamese(self):
        i18n.set_language("vi")

        assert StepCaption.grade(Grade.AGAIN) == "Again"  # Anki's word, kept
        assert StepCaption.wait(3 * 1440.0) == "3 ngày"
