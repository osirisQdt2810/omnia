"""The grade through the pipeline, in order: 100 Typing Accuracy, 105 Voice Answer, 110 Memory
Stages, 200 Overdue Guard (ADR-028, ADR-084, ADR-091, ADR-092).

The measuring graders are real-shaped stand-ins (each folds the pipeline's score adjusters before
mapping its score to a band, as the real ones do); Memory Stages' transformer and adjuster are the
plugin's own, and Overdue Guard's decision is its own rule.
"""

from __future__ import annotations

import types
from typing import Optional

import pytest

from omnia.core.reviewer.ease_pipeline import EasePipeline, MeasuredEase, trace_ease
from omnia.core.system import anki_compat
from omnia.plugins.grading.overdue_guard.detection.rule import OverdueRule
from omnia.plugins.reviewing.word_mastery import WordMasteryPlugin
from omnia.plugins.reviewing.word_mastery.quiz import HintStyle
from omnia.plugins.reviewing.word_mastery.stages.forms import (
    AnswerForm,
    ShowPlan,
    Strength,
)
from omnia.plugins.reviewing.word_mastery.stages.grading import (
    ChoicePick,
    TemplateScore,
)
from omnia.plugins.reviewing.word_mastery.stages.template_spec import (
    NoteTypeSetup,
    TemplateSpec,
)

_SPEC = TemplateSpec("Card 2", answer_field="Front")
_CARD = types.SimpleNamespace(id=1, reps=4)


def _bands(score: float, easy_from: float) -> int:
    if score >= easy_from:
        return 4
    if score >= 0.8:
        return 3
    return 2 if score >= 0.5 else 1


class _Graders:
    """The four graders around one plugin, one answer each."""

    def __init__(
        self, monkeypatch, form: Optional[AnswerForm], hint=None, *, easy_from=0.95
    ):
        monkeypatch.setattr(anki_compat, "card_note_type_name", lambda card: "Basic")
        self.pipeline = EasePipeline()
        self.plugin = WordMasteryPlugin()
        self.plugin._setups = {
            "Basic": NoteTypeSetup("Basic", templates={"Card 2": _SPEC})
        }
        self.plugin._plans[(1, 4)] = ShowPlan(
            1, 4, _SPEC, form, Strength.MID, hint=hint
        )
        self.pipeline.add_score_adjuster("word_mastery", self.plugin._adjust, 110)
        self.typed: Optional[float] = None
        self.spoken: Optional[float] = None
        self.overdue = False
        self.easy_from = easy_from
        self.rule = OverdueRule(ratio=0.2, min_days=1, force_again_after_days=0)

    def _typing(self, card, ease):
        if self.typed is None:
            return None
        score = self.pipeline.adjust_score(card, self.typed)
        return MeasuredEase(_bands(score, self.easy_from), score)

    def _voice(self, card, ease):
        if self.spoken is None:
            return None
        score = self.pipeline.adjust_score(card, self.spoken)
        return MeasuredEase(_bands(score, self.easy_from), score)

    def _overdue(self, card, ease):
        score = ease.score if isinstance(ease, MeasuredEase) else None
        late = 30.0 if self.overdue else 0.0
        return self.rule.forced_ease(int(ease), 10.0, late, 12.0, score)

    def grade(self, press: int = 3) -> int:
        from omnia.core.reviewer.ease_pipeline import _Entry

        entries = sorted(
            [
                _Entry(100, "typed_accuracy", self._typing),
                _Entry(105, "voice_answer", self._voice),
                _Entry(110, "word_mastery", self.plugin._transform, True),
                _Entry(200, "overdue_guard", self._overdue),
            ]
        )
        return trace_ease(_CARD, press, entries).final


class TestAChoice:
    def test_a_right_pick_replaces_the_measured_pick_with_a_plain_good(
        self, monkeypatch
    ):
        graders = _Graders(monkeypatch, AnswerForm.CHOICE)
        graders.typed = 1.0  # the pick typed into the hidden box: a perfect "answer"
        graders.plugin._picks[1] = ChoicePick(1, True)
        assert graders.grade() == 3

    def test_a_wrong_pick_is_again(self, monkeypatch):
        graders = _Graders(monkeypatch, AnswerForm.CHOICE)
        graders.typed = 0.2
        graders.plugin._picks[1] = ChoicePick(1, False)
        assert graders.grade() == 1

    def test_an_overdue_pick_is_hard_but_a_perfect_typed_answer_stays_good(
        self, monkeypatch
    ):
        graders = _Graders(monkeypatch, AnswerForm.CHOICE)
        graders.overdue = True
        graders.plugin._picks[1] = ChoicePick(1, True)
        assert graders.grade() == 2

        typed = _Graders(monkeypatch, AnswerForm.TYPE, easy_from=1.01)
        typed.overdue = True
        typed.typed = 1.0
        assert typed.grade() == 3


class TestACue:
    @pytest.mark.parametrize(
        ("style", "grade"), [(HintStyle.FILL_BLANKS, 4), (HintStyle.SCRAMBLE, 3)]
    )
    def test_the_penalty_decides_whether_a_perfect_cue_is_easy(
        self, monkeypatch, style, grade
    ):
        graders = _Graders(monkeypatch, AnswerForm.CUE, style)
        graders.typed = 1.0
        assert graders.grade() == grade

    def test_with_easy_from_one_hundred_a_cue_is_never_easy(self, monkeypatch):
        graders = _Graders(
            monkeypatch, AnswerForm.CUE, HintStyle.FIRST_LAST, easy_from=1.0
        )
        graders.typed = 1.0
        assert graders.grade() == 3

    def test_the_type_form_is_not_penalised(self, monkeypatch):
        graders = _Graders(monkeypatch, AnswerForm.TYPE)
        graders.typed = 1.0
        assert graders.grade() == 4

    def test_a_self_mark_yields_to_voice_answers_measurement(self, monkeypatch):
        graders = _Graders(monkeypatch, AnswerForm.CUE, HintStyle.FIRST_LAST)
        graders.plugin._overlay = types.SimpleNamespace(
            self_marks=lambda card: True, scores=lambda card: True
        )
        graders.plugin._scores[1] = TemplateScore(1, 4, 1000, 1)  # marked 1 of 4
        graders.spoken = 0.9  # Voice Answer heard most of it
        assert graders.grade() == 3  # 0.9 less the 3 % first-last penalty: Good
        graders.plugin._scores[1] = TemplateScore(1, 4, 1000, 1)
        graders.spoken = None
        assert graders.grade() == 2  # unheard: the self-mark grades (some right: Hard)


class TestNothingStaged:
    def test_the_press_stands(self, monkeypatch):
        assert _Graders(monkeypatch, AnswerForm.TYPE).grade(3) == 3
        assert _Graders(monkeypatch, None).grade(2) == 2
