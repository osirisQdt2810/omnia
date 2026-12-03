"""The answer overlay: Memory Stages asks the question itself, for any note type.

Pure (no ``aqt``/``anki`` imports, no web assets): what to ask is decided here; the reviewer
glue (:mod:`.answer_overlay`) reads the note's fields and hands the result to the web injector.
The settings it reads are :class:`~.overlay_settings.OverlaySpec`.

A note type opts in by naming its **answer field** (what the learner must recall); a **cue
field** (a hint) and a **choices field** (wrong options) are optional. On the question side of
its Core and Truth cards a panel is drawn at the bottom of the card area, outside the card's
own HTML, in the format Memory Stages chose:

* **choice** — the answer and three wrong options as buttons. A click marks it right or wrong,
  shows the answer, reports the score through the template-score seam and flips.
* **cued** — the hint (the cue field with the answer masked, or the answer's first letters) and
  a button that flips. No score: the learner (or Auto Flip) grades as usual.
* **produce** — a text box; Enter checks the attempt (:meth:`.quiz.AnswerText.matches`, an
  exact match after normalising: a typo is wrong), the score is staged and the card flips.
  Enter on an empty box is "I don't know". A card whose own front already has Anki's
  ``{{type:...}}`` box gets no second box: Typing Accuracy measures that one.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from typing import Any, Optional

from omnia.core.i18n import Text, tr
from omnia.plugins.word_mastery.logic import RecallFormat, SupportedFormats
from omnia.plugins.word_mastery.overlay_settings import OverlaySpec
from omnia.plugins.word_mastery.quiz import (
    DISTRACTOR_COUNT,
    AnswerText,
    ChoiceList,
    CueMasker,
    DistractorPool,
    seeded_order,
)

#: How long the result stays on screen before the card flips (milliseconds).
FLIP_DELAY_MS = 1000

#: The words the panel shows, resolved into Omnia's language when a question is drawn.
LABELS = {
    "show_answer": Text("Show answer", "Xem đáp án"),
    "check": Text("Check", "Kiểm tra"),
    "placeholder": Text(
        "Type the answer, then Enter (Enter alone: I don't know)",
        "Gõ đáp án rồi Enter (chỉ Enter: tôi không biết)",
    ),
    "right": Text("Right", "Đúng"),
    "wrong": Text("Not quite — the answer is", "Chưa đúng — đáp án là"),
    "hint": Text("Hint", "Gợi ý"),
}


@dataclass(frozen=True)
class OverlayQuestion:
    """What the panel asks for one card.

    Attributes:
        kind: The format drawn (``cued`` when a choice could not be built).
        card_id: The card on screen; sent back with the score.
        answer: The answer.
        options: Choice only: the answer and the distractors, in display order.
        cue: Cued only: the hint.
        fill_type_box: The card's own ``{{type:...}}`` box asks for the answer field, so a
            choice click types the pick into it (its answer side then compares the pick).
    """

    kind: RecallFormat
    card_id: int
    answer: AnswerText
    options: tuple[str, ...] = ()
    cue: str = ""
    fill_type_box: bool = False

    @property
    def reports_score(self) -> bool:
        """Choice and produce measure the answer; cued leaves the grade to the learner."""
        return self.kind is not RecallFormat.CUED

    def payload(self) -> dict[str, Any]:
        """The JSON object ``window.omniaOverlay.render`` draws.

        The produce format carries no answer: the attempt is checked on the Python side, which
        sends the answer back with the result.
        """
        out: dict[str, Any] = {
            "kind": self.kind.value,
            "card_id": self.card_id,
            "flip_ms": FLIP_DELAY_MS,
            "fill_type_box": self.fill_type_box,
            "labels": {key: tr(label) for key, label in LABELS.items()},
        }
        if self.kind is RecallFormat.CHOICE:
            out["options"] = list(self.options)
            out["correct"] = self.options.index(self.answer.shown)
            out["answer"] = self.answer.shown
        elif self.kind is RecallFormat.CUED:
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
    """Builds the :class:`OverlayQuestion` for one card from its note's plain-text fields."""

    masker: CueMasker = field(default_factory=CueMasker)

    def build(
        self,
        spec: OverlaySpec,
        fmt: RecallFormat,
        fields: Mapping[str, str],
        *,
        card_id: int,
        seed: str,
        pool: Optional[DistractorPool] = None,
        supported: Optional[SupportedFormats] = None,
        typed_fields: tuple[str, ...] = (),
    ) -> Optional[OverlayQuestion]:
        """The question to draw, or None for no panel.

        Args:
            spec: The note type's overlay settings.
            fmt: The format Memory Stages chose (already one the note type supports).
            fields: The note's fields as plain text, by name.
            card_id: The card on screen.
            seed: Varies options and their order per card and review (``"<card id>:<reps>"``).
            pool: Other notes' answers, for automatic distractors (None: none).
            supported: The note type's supported formats (None: all): a choice that cannot be
                built falls back to the nearest OTHER supported format (cued when only choice
                is ticked).
            typed_fields: The fields the card's own ``{{type:...}}`` boxes ask for (empty: the
                card has no typing box).

        None when there is no answer to ask (an empty answer field), and for produce on a card
        with its own typing box.
        """
        answer = AnswerText(fields.get(spec.answer_field, ""))
        if answer.is_empty:
            return None
        question = OverlayQuestion(
            fmt,
            card_id,
            answer,
            fill_type_box=spec.answer_field in typed_fields,
        )
        if fmt is RecallFormat.CHOICE:
            wrong = self._distractors(spec, answer, fields, seed, pool)
            if len(wrong) == DISTRACTOR_COUNT:
                options = seeded_order([answer.shown, *wrong], f"{seed}:order")
                return replace(question, options=tuple(options))
            fmt = self._fallback(supported or SupportedFormats())
            question = replace(question, kind=fmt)
        if fmt is RecallFormat.PRODUCE:
            return None if typed_fields else question
        return replace(question, cue=self._cue(spec, answer, fields))

    @staticmethod
    def _distractors(
        spec: OverlaySpec,
        answer: AnswerText,
        fields: Mapping[str, str],
        seed: str,
        pool: Optional[DistractorPool],
    ) -> list[str]:
        """Written options first (seeded), topped up from ``pool`` when there are too few."""
        written = ChoiceList.parse(fields.get(spec.choices_field, "")) or []
        chosen = seeded_order(ChoiceList.without_answer(written, answer), seed)
        chosen = chosen[:DISTRACTOR_COUNT]
        missing = DISTRACTOR_COUNT - len(chosen)
        if missing and pool is not None:
            chosen += pool.pick(answer, seed, count=missing, exclude=chosen)
        return chosen

    @staticmethod
    def _fallback(supported: SupportedFormats) -> RecallFormat:
        rest = supported.formats - {RecallFormat.CHOICE}
        if not rest:
            return RecallFormat.CUED
        return SupportedFormats(frozenset(rest)).fit(RecallFormat.CHOICE)

    def _cue(
        self, spec: OverlaySpec, answer: AnswerText, fields: Mapping[str, str]
    ) -> str:
        hint = fields.get(spec.cue_field, "").strip() if spec.cue_field else ""
        if not hint or spec.cue_field == spec.answer_field:
            return answer.letter_cue()
        return self.masker.mask(hint, answer)
