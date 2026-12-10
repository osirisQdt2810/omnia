"""The answer panel: what Memory Stages asks on a card's question side, for any note type.

Pure: no ``aqt``/``anki`` imports, no web assets. What to ask is decided here from the card's
:class:`~..stages.forms.ShowPlan`; the reviewer glue (:mod:`.answer`) reads the note's fields
and hands the result to the web injector. A panel is drawn at the bottom of the card area,
outside the card's own HTML:

* **choice** — the answer and three wrong options as buttons (stacked one per line when they
  are sentences). A click is marked right or wrong on the spot and published as a core answer
  event, with the time it took; Memory Stages grades nothing (ADR-094). When the card has a
  typing box, the box is hidden and the pick is typed into it, so the back still compares it.
* **cue** — a hint in the card template's cue style (``r e _ i _ _ e _ t``). Typed answers go
  in the card's own box. A spoken answer's hint hides its key phrases instead, and the learner
  says the whole answer.
* **type** — nothing for a typed answer (the card's own box asks); a spoken answer gets a
  prompt to say it, then to show it.
"""

from __future__ import annotations

import json
import zlib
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
    PhraseCue,
    ScopedPool,
    is_sentence,
    seeded_order,
)
from omnia.plugins.reviewing.word_mastery.rendering.masking import AnswerMask
from omnia.plugins.reviewing.word_mastery.stages.forms import AnswerForm, ShowPlan
from omnia.plugins.reviewing.word_mastery.stages.template_spec import TemplateSpec

#: How long the result stays on screen before the card flips (milliseconds).
FLIP_DELAY_MS = 1000

#: The words the panel shows, resolved into Omnia's language when a question is drawn.
LABELS = {
    "show_answer": Text("Show answer", "Xem đáp án"),
    "right": Text("Right", "Đúng"),
    "wrong": Text("Not quite — the answer is", "Chưa đúng — đáp án là"),
    "hint": Text("Hint", "Gợi ý"),
    "say": Text(
        "Say the answer out loud, then show it", "Nói to câu trả lời, rồi xem đáp án"
    ),
}

#: What the panel draws (``OverlayQuestion.panel``): the one value the page switches on.
PANEL_CHOICE = "choice"
PANEL_HINT = "hint"
PANEL_SAY = "say"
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
        phrases: Cue only: the key phrases masked in ``cue``, in answer order.
        spoken: The answer is said aloud (a type form draws a prompt to say it).
        stack: Choice only: the options are sentences, shown one per line.
        hint: Cue only: the style the hint is drawn in.
    """

    kind: AnswerForm
    card_id: int
    answer: AnswerText
    options: tuple[str, ...] = ()
    cue: str = ""
    hide_type_box: bool = False
    phrases: tuple[str, ...] = ()
    spoken: bool = False
    stack: bool = False
    hint: Optional[HintStyle] = None

    @property
    def panel(self) -> str:
        """What is drawn: a ``PANEL_*`` value, derived once from the form and the mode."""
        if self.kind is AnswerForm.CHOICE:
            return PANEL_CHOICE
        if self.kind is AnswerForm.CUE:
            return PANEL_HINT
        return PANEL_SAY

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
        answer = AnswerText(
            fields.get(spec.answer_field, ""), split_long=not spec.spoken
        )
        if answer.is_empty:
            return None
        question = OverlayQuestion(plan.form, plan.card_id, answer, spoken=spec.spoken)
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
            return question if spec.spoken else None
        return self._cue(question, plan, fields, hint)

    def preview(
        self,
        spec: TemplateSpec,
        fields: Mapping[str, str],
        seed: str,
        pool: Optional[ScopedPool] = None,
    ) -> dict[str, Any]:
        """How one note's card of ``spec`` is asked in each form, for the settings page.

        Args:
            spec: The card template's setup as the page shows it.
            fields: The note's fields as plain text, by name.
            seed: Varies the options, the hint and its style (the page's sample note).
            pool: Other notes' answers, for automatic distractors.

        Returns:
            ``{"asks": bool, "choice", "cue", "type", "swap"}``: each form's panel payload (None
            for no panel), and each front pair's swapped-in field the note fills, one line
            each as ``<field>: <text>`` with the answer hidden ("" for none). ``asks`` False for
            a card template that asks nothing.
        """
        if not spec.asks:
            return {"asks": False}
        answer = AnswerText(
            fields.get(spec.answer_field, ""), split_long=not spec.spoken
        )
        out: dict[str, Any] = {"asks": True, "answer": answer.shown}
        hint = self.hints.choose(spec.cue_style, answer.first_spelling, seed)
        number = zlib.crc32(seed.encode("utf-8"))  # the same sample, the same options
        for form in AnswerForm:
            plan = ShowPlan(number, 0, spec, form, hint=hint)
            question = self.build(plan, fields, pool=pool, typed_box=not spec.spoken)
            out[form.value] = question.payload() if question is not None else None
        lines = []
        for pair in spec.front_swaps:
            swapped = _value(fields, pair.target)
            if swapped and spec.swap_mask:
                swapped = AnswerMask().apply(swapped, answer)
            if swapped:
                lines.append(f"{pair.target}: {swapped}")
        out["swap"] = "\n".join(lines)
        return out

    def _cue(
        self,
        question: OverlayQuestion,
        plan: ShowPlan,
        fields: Mapping[str, str],
        hint: Optional[HintStyle],
    ) -> Optional[OverlayQuestion]:
        """A cue: the answer hinted in ``hint``'s style, or its key phrases hidden in it."""
        spec = plan.spec
        answer = question.answer
        if spec.spoken:
            style = hint or HintStyle.FIRST_LAST
            listed = ChoiceList.parse(_value(fields, spec.cue_phrases_field)) or []
            cue, phrases = PhraseCue.hinted(
                lambda text: self.hints.hint(style, text, plan.seed)
            ).mask(answer, listed)
            if not phrases:
                cue = answer.letter_cue()
            return replace(question, cue=cue, phrases=phrases, hint=style)
        if hint is None:
            return None  # too short for a hint: the box alone asks for it
        cue = self.hints.hint(hint, answer.first_spelling, plan.seed)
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
