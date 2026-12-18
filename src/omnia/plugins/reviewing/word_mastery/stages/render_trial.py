"""The setup check's trial render: each swap pair rendered on a few notes before it is saved.

Pure: no ``aqt``/``anki`` imports. The page's glue renders a note's card through the reviewer's
own in-memory template copy (:meth:`~..rendering.renderer.CardRenderer.copy`) and hands back
what came out (:class:`~..rendering.outcome.RenderOutcome`); this decides which notes to try
and what the outcomes mean:

* a front pair that breaks the card (``render_failed``) or leaves its front blank
  (``front_empty``) blocks the save; one whose front still names the answer while it should be
  hidden is a warning (``front_unmasked``);
* a back pair that breaks the card blocks the save (``back_render_failed``).

Each pair is tried on up to :data:`NOTES_PER_PAIR` sampled notes that fill its second field (a
note that leaves it empty keeps the first anyway). At review a showing whose render breaks the
same way is drawn without its swaps (the renderer's fallback). An error in a template's own
script cannot be seen by any render here.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Optional

from omnia.core.language.notes.field_kind import KIND_TEXT, FieldKind
from omnia.core.language.notes.text import strip_markup
from omnia.plugins.reviewing.word_mastery.quiz import AnswerText
from omnia.plugins.reviewing.word_mastery.rendering.outcome import RenderOutcome
from omnia.plugins.reviewing.word_mastery.stages.forms import AnswerForm
from omnia.plugins.reviewing.word_mastery.stages.levels import Round
from omnia.plugins.reviewing.word_mastery.stages.plan import ShowPlan
from omnia.plugins.reviewing.word_mastery.stages.setup_checks import SetupWarning
from omnia.plugins.reviewing.word_mastery.stages.template_spec import (
    SwapPair,
    TemplateSpec,
)

#: How many notes filling a pair's second field are rendered to try it.
NOTES_PER_PAIR = 20

#: Renders note ``id``'s card of the plan's template as the plan says; None when the note has
#: no such card.
Render = Callable[[int, ShowPlan], Optional[RenderOutcome]]


@dataclass(frozen=True)
class RenderTrial:
    """Renders each swap pair of a card template on a sample of notes, and says what broke.

    Attributes:
        render: Renders one note's card for one plan.
    """

    render: Render

    def run(
        self, spec: TemplateSpec, notes: Sequence[tuple[int, Mapping[str, str]]]
    ) -> list[SetupWarning]:
        """Every finding of ``spec``'s pairs on ``notes`` (``(note id, stored fields)``)."""
        plan = self.typed_plan(spec)
        found: list[SetupWarning] = []
        for pair in spec.front_swaps:
            found += self._front(spec, replace(plan, front_swap=pair), pair, notes)
        for pair in spec.back_audio_swaps:
            found += self._back(spec, replace(plan, back_swap=pair), pair, notes)
        return found

    @staticmethod
    def typed_plan(spec: TemplateSpec) -> ShowPlan:
        """A showing of ``spec`` at Level 1's type form (as a card that has lasted is asked)."""
        if not spec.asks:
            return ShowPlan(0, 0, spec, None)
        typed = AnswerForm.TYPE
        round_ = Round(1, typed, spec.answer_field, AnswerText(""))
        return ShowPlan(0, 0, spec, typed, forms=(typed,), round=round_)

    def _front(
        self,
        spec: TemplateSpec,
        plan: ShowPlan,
        pair: SwapPair,
        notes: Sequence[tuple[int, Mapping[str, str]]],
    ) -> list[SetupWarning]:
        broken = blank = shown = 0
        tried = 0
        for nid, fields in self._filling(pair, notes):
            outcome = self.render(nid, plan)
            if outcome is None:
                continue
            tried += 1
            if outcome.broken:
                broken += 1
            elif outcome.blank_front:
                blank += 1
            elif self._should_hide(spec, pair, fields) and outcome.shows_answer(
                AnswerText(strip_markup(fields.get(spec.answer_field, "") or ""))
            ):
                shown += 1
        return [
            SetupWarning.of(
                code, template=spec.name, field=pair.target, count=count, total=tried
            )
            for code, count in (
                ("render_failed", broken),
                ("front_empty", blank),
                ("front_unmasked", shown),
            )
            if count
        ]

    def _back(
        self,
        spec: TemplateSpec,
        plan: ShowPlan,
        pair: SwapPair,
        notes: Sequence[tuple[int, Mapping[str, str]]],
    ) -> list[SetupWarning]:
        outcomes = [self.render(nid, plan) for nid, _f in self._filling(pair, notes)]
        tried = [o for o in outcomes if o is not None]
        broken = sum(1 for o in tried if o.broken)
        if not broken:
            return []
        return [
            SetupWarning.of(
                "back_render_failed",
                template=spec.name,
                field=pair.target,
                count=broken,
                total=len(tried),
            )
        ]

    @staticmethod
    def _filling(
        pair: SwapPair, notes: Sequence[tuple[int, Mapping[str, str]]]
    ) -> list[tuple[int, Mapping[str, str]]]:
        """The first notes that fill the pair's second field, at most :data:`NOTES_PER_PAIR`."""
        filled = [n for n in notes if str(n[1].get(pair.target, "") or "").strip()]
        return filled[:NOTES_PER_PAIR]

    @staticmethod
    def _should_hide(
        spec: TemplateSpec, pair: SwapPair, fields: Mapping[str, str]
    ) -> bool:
        """The answer is to be hidden in this note's swapped-in text."""
        return (
            spec.asks
            and spec.swap_mask
            and FieldKind.of(fields.get(pair.target, "") or "") == KIND_TEXT
            and bool(strip_markup(fields.get(spec.answer_field, "") or "").strip())
        )
