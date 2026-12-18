"""Plans forced to a form, for the tests of what reads a plan (the panel, the renderer)."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import replace
from typing import Optional

from omnia.plugins.reviewing.word_mastery.quiz import HintStyle
from omnia.plugins.reviewing.word_mastery.stages.forms import AnswerForm, FormPolicy
from omnia.plugins.reviewing.word_mastery.stages.levels import (
    LevelOne,
    Round,
    RoundRequest,
)
from omnia.plugins.reviewing.word_mastery.stages.plan import ShowPlan
from omnia.plugins.reviewing.word_mastery.stages.template_spec import TemplateSpec
from tests.plugins.reviewing.word_mastery.stages.memory_fakes import memory_at


def level_one_plan(
    spec: TemplateSpec,
    fields: Mapping[str, str],
    form: Optional[AnswerForm],
    *,
    card_id: int = 7,
    reps: int = 2,
    hint: Optional[HintStyle] = None,
    **plan: object,
) -> ShowPlan:
    """``spec``'s Level-1 showing asked as ``form`` (None: a showing that asks nothing)."""
    request = RoundRequest(
        card_id, reps, spec, memory_at(10, 0.9), fields, FormPolicy()
    )
    round_: Optional[Round] = LevelOne().round(request)
    if form is None or round_ is None:
        return ShowPlan(card_id, reps, spec, None, **plan)  # type: ignore[arg-type]
    round_ = replace(round_, wanted=form)
    forms = spec.forms.order(form)
    return ShowPlan(
        card_id,
        reps,
        spec,
        forms[0] if forms else None,
        hint=hint,
        forms=forms,
        round=round_ if forms else None,
        **plan,  # type: ignore[arg-type]
    )
