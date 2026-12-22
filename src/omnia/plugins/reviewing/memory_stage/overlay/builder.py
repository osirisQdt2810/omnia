"""The answer panel: what Memory Stages asks on a card's question side, for any note type.

Pure: no ``aqt``/``anki`` imports, no web assets. What to ask is decided here from the card's
:class:`~..stages.plan.ShowPlan`; the reviewer glue (:mod:`.answer`) reads the note's fields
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

The form drawn is the first of the plan's forms that can be asked (:class:`~..stages.forms.FormAsker`:
a choice short of wrong options moves on to the next form the template allows). A Level-2 round
adds its target's label above the panel, as a badge (a typed round draws the badge alone).

Drawn in Anki's previewer too, for the settings page's preview (:mod:`.preview`): there a pick
only shows right or wrong, and nothing is graded or reviewed.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Optional

from omnia.core.language.i18n import Text, tr
from omnia.plugins.reviewing.memory_stage.quiz import AnswerText, HintStyle, ScopedPool
from omnia.plugins.reviewing.memory_stage.stages.forms import (
    AnswerForm,
    FormAsker,
    FormRequest,
)
from omnia.plugins.reviewing.memory_stage.stages.plan import ShowPlan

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
#: A typed Level-2 round: only its badge.
PANEL_BADGE = "badge"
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
        badge: A Level-2 round's label (``"Synonym"``), drawn above the panel; ``""``: none.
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
    badge: str = ""

    @property
    def panel(self) -> str:
        """What is drawn: a ``PANEL_*`` value, derived once from the form."""
        if self.kind is AnswerForm.CHOICE:
            return PANEL_CHOICE
        if self.kind is AnswerForm.TYPE:
            return PANEL_BADGE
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
            "badge": self.badge,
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


class OverlayBuilder:
    """Builds the :class:`OverlayQuestion` for one showing from its plan's round.

    Args:
        asker: Asks the first of a showing's forms that can be asked (injected in tests).
    """

    def __init__(self, asker: Optional[FormAsker] = None) -> None:
        self._asker = asker or FormAsker()

    def build(
        self,
        plan: ShowPlan,
        *,
        pool: Optional[ScopedPool],
        typed_box: bool,
    ) -> Optional[OverlayQuestion]:
        """The question to draw, or None for no panel.

        Args:
            plan: The showing's plan (one that asks nothing draws no panel).
            pool: Other notes' answers, for the wrong options a choice still lacks (None:
                none).
            typed_box: The card, as rendered, has a typing box.
        """
        round_ = plan.round
        if round_ is None or not plan.forms or round_.answer.is_empty:
            return None
        request = FormRequest(
            seed=plan.seed,
            answer=round_.answer,
            cue_style=plan.spec.cue_style,
            written=round_.written,
            pool=pool,
            group=round_.group,
            distinct=round_.distinct,
            excluded=round_.excluded,
        )
        asked = self._asker.ask(plan.forms, request)
        if asked is None:
            return None
        question = OverlayQuestion(
            asked.form,
            plan.card_id,
            asked.answer,
            options=asked.options,
            cue=asked.cue,
            stack=asked.stack,
            hint=asked.hint,
            hide_type_box=typed_box and asked.form is AnswerForm.CHOICE,
            badge=round_.badge,
        )
        if asked.form is AnswerForm.TYPE and not round_.badge:
            return None  # the box alone asks
        return question
