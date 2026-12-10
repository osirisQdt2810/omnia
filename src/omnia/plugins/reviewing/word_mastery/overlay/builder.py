"""The answer panel: what Memory Stages asks on a card's question side, for any note type.

Pure: no ``aqt``/``anki`` imports, no web assets. What to ask is decided here from the card's
:class:`~..stages.forms.ShowPlan`; the reviewer glue (:mod:`.answer`) reads the note's fields
and hands the result to the web injector. A panel is drawn at the bottom of the card area,
outside the card's own HTML:

* **choice** — the answer and three wrong options as buttons (stacked one per line when they
  are sentences). A click is marked right or wrong on the spot and published as a core answer
  event, with the time it took; Memory Stages grades nothing (ADR-094). When the card has a
  typing box, the box is hidden and the pick is typed into it, so the back still compares it.
* **cue** — a hint in the card template's cue style (``r e _ i _ _ e _ t``); the answer goes in
  the card's one box (its own ``{{type:}}`` box, else the one Memory Stages adds), typed or
  filled by Voice Answer.
* **type** — no panel: the box alone asks.

Drawn in Anki's previewer too, for the settings page's preview (:mod:`.preview`): there a pick
only shows right or wrong, and nothing is graded or reviewed.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from typing import Any, Optional

from omnia.core.language.i18n import Text, tr
from omnia.plugins.reviewing.word_mastery.quiz import (
    DISTRACTOR_COUNT,
    AnswerText,
    ChoiceList,
    HintMaker,
    HintStyle,
    ScopedPool,
    is_sentence,
    seeded_order,
)
from omnia.plugins.reviewing.word_mastery.stages.forms import AnswerForm, ShowPlan

#: How long the result stays on screen before the card flips (milliseconds).
FLIP_DELAY_MS = 1000

#: The words the panel shows, resolved into Omnia's language when a question is drawn.
LABELS = {
    "show_answer": Text("Show answer", "Xem đáp án"),
    "right": Text("Right", "Đúng"),
    "wrong": Text("Not quite — the answer is", "Chưa đúng — đáp án là"),
    "hint": Text("Hint", "Gợi ý"),
    "type_here": Text("Type the answer", "Gõ câu trả lời"),
}

#: What the panel draws (``OverlayQuestion.panel``): the one value the page switches on.
PANEL_CHOICE = "choice"
PANEL_HINT = "hint"
#: The panels that wait for an answer given on them (and so hold Auto Flip's question timer).
SCORED_PANELS = frozenset({PANEL_CHOICE})


@dataclass(frozen=True)
class OverlayQuestion:
    """What the panel asks for one card.

    Attributes:
        kind: The form drawn (``cue`` when a choice could not be built).
        card_id: The card on screen; sent back with a pick or a score.
        answer: The answer.
        options: Choice only: the answer and the distractors, in display order.
        cue: Cue only: the hint.
        hide_type_box: Choice only: the card has a typing box, hidden while the options show
            and filled with the pick.
        stack: Choice only: the options are sentences, shown one per line.
        hint: Cue only: the style the hint is drawn in.
        preview: Drawn in Anki's previewer: a pick only shows right or wrong, and is never
            sent to be published or graded.
    """

    kind: AnswerForm
    card_id: int
    answer: AnswerText
    options: tuple[str, ...] = ()
    cue: str = ""
    hide_type_box: bool = False
    stack: bool = False
    hint: Optional[HintStyle] = None
    preview: bool = False

    @property
    def panel(self) -> str:
        """What is drawn: a ``PANEL_*`` value, derived once from the form."""
        if self.kind is AnswerForm.CHOICE:
            return PANEL_CHOICE
        return PANEL_HINT

    @property
    def reports_score(self) -> bool:
        """The panel waits for an answer given on it: a choice."""
        return self.panel in SCORED_PANELS

    @property
    def correct_index(self) -> int:
        """Choice only: where the answer is among the options (-1 when not a choice)."""
        if self.answer.shown in self.options:
            return self.options.index(self.answer.shown)
        return -1

    def payload(self) -> dict[str, Any]:
        """The JSON object ``window.omniaOverlay.render`` draws (it switches on ``panel``).

        A choice carries no answer index the page grades by: the pick is sent to Python,
        which compares it with the question it drew.
        """
        panel = self.panel
        out: dict[str, Any] = {
            "panel": panel,
            "kind": self.kind.value,
            "card_id": self.card_id,
            "flip_ms": FLIP_DELAY_MS,
            "hide_type_box": self.hide_type_box,
            "preview": self.preview,
            "labels": {key: tr(label) for key, label in LABELS.items()},
        }
        if panel == PANEL_CHOICE:
            out["options"] = list(self.options)
            out["correct"] = self.correct_index
            out["answer"] = self.answer.shown
            out["stack"] = self.stack
        elif panel == PANEL_HINT:
            out["cue"] = self.cue
        return out

    def render_js(self) -> str:
        """The statement that draws this question (the library is injected before it)."""
        return (
            "window.omniaOverlay && window.omniaOverlay.render("
            f"{json.dumps(self.payload())});"
        )


@dataclass(frozen=True)
class OverlayBuilder:
    """Builds the :class:`OverlayQuestion` for one showing from its note's plain-text fields."""

    hints: HintMaker = field(default_factory=HintMaker)

    def build(
        self,
        plan: ShowPlan,
        fields: Mapping[str, str],
        *,
        pool: Optional[ScopedPool],
        typed_box: bool,
    ) -> Optional[OverlayQuestion]:
        """The question to draw, or None for no panel.

        Args:
            plan: The showing's plan (a self-asking card's has no form: no panel).
            fields: The note's fields as plain text, by name.
            pool: Other notes' answers, for automatic distractors (None: none).
            typed_box: The card, as rendered, has a typing box.
        """
        spec = plan.spec
        if plan.form is None:
            return None
        answer = AnswerText(fields.get(spec.answer_field, ""))
        if answer.is_empty:
            return None
        question = OverlayQuestion(plan.form, plan.card_id, answer)
        hint = plan.hint
        if plan.form is AnswerForm.CHOICE:
            wrong = self._distractors(plan, answer, fields, pool)
            if len(wrong) == DISTRACTOR_COUNT:
                options = seeded_order([answer.shown, *wrong], f"{plan.seed}:order")
                stack = any(is_sentence(option) for option in options)
                return replace(
                    question,
                    options=tuple(options),
                    stack=stack,
                    hide_type_box=typed_box,
                )
            # Too few wrong options: asked as a cue instead.
            question = replace(question, kind=AnswerForm.CUE)
            hint = self.hints.choose(spec.cue_style, answer.first_spelling, plan.seed)
        if question.kind is AnswerForm.TYPE:
            return None
        return self._cue(question, plan, hint)

    def _cue(
        self,
        question: OverlayQuestion,
        plan: ShowPlan,
        hint: Optional[HintStyle],
    ) -> Optional[OverlayQuestion]:
        """A cue: the answer hinted in ``hint``'s style."""
        if hint is None:
            return None  # too short for a hint: the box alone asks for it
        cue = self.hints.hint(hint, question.answer.first_spelling, plan.seed)
        return replace(question, cue=cue, hint=hint)

    @staticmethod
    def _distractors(
        plan: ShowPlan,
        answer: AnswerText,
        fields: Mapping[str, str],
        pool: Optional[ScopedPool],
    ) -> list[str]:
        """Written options first (seeded), topped up from ``pool`` when there are too few.

        The pool is scoped by the note's group and distinct values: same group first, never
        the same distinct value.
        """
        spec = plan.spec
        written = ChoiceList.parse(fields.get(spec.choices_field, "")) or []
        chosen = seeded_order(ChoiceList.without_answer(written, answer), plan.seed)
        chosen = chosen[:DISTRACTOR_COUNT]
        missing = DISTRACTOR_COUNT - len(chosen)
        if missing and pool is not None:
            chosen += pool.pick(
                answer,
                plan.seed,
                count=missing,
                exclude=chosen,
                group=_value(fields, spec.group_field),
                distinct=_value(fields, spec.distinct_field),
            )
        return chosen


def _value(fields: Mapping[str, str], name: str) -> str:
    """The plain text of field ``name`` (empty when no field is named or it is missing)."""
    return fields.get(name, "").strip() if name else ""
