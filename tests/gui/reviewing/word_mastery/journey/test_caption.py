"""What the journey preview's info bar says of a review, and why (journey.caption)."""

from __future__ import annotations

from dataclasses import replace

import pytest

from omnia.core.language import i18n
from omnia.gui.reviewing.word_mastery.journey.caption import StepCaption
from omnia.gui.reviewing.word_mastery.journey.simulation import JourneyStep, Reason
from omnia.plugins.reviewing.word_mastery.quiz import HintStyle
from omnia.plugins.reviewing.word_mastery.stages.forms import (
    AnswerForm,
    FormPolicy,
    ShowPlan,
)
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
                Reason.FORWARD,
                AnswerForm.TYPE,
                "Kept at type: the path only goes forward",
            ),
        ],
    )
    def test_each_reason_quotes_the_threshold_it_comes_from(self, reason, form, said):
        assert _CAPTION.why(_step(form, reason)) == said

    def test_a_self_asking_card_names_its_level(self):
        spec = TemplateSpec("Recall")

        at_type = _CAPTION.why(_step(None, Reason.TYPE, spec))

        assert at_type == "R ≥ 85 % and S ≥ 7 days → the type level"
