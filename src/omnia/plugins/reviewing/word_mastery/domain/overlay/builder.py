"""The answer overlay: Memory Stages asks the question itself, for any note type.

Pure (no ``aqt``/``anki`` imports, no web assets): what to ask is decided here; the reviewer
glue (:mod:`.answer_overlay`) reads the note's fields and hands the result to the web injector.
The settings it reads are :class:`~.spec.OverlaySpec`.

A note type opts in by naming its **answer field** (what the learner must recall); a **cue
field** (a hint) and a **choices field** (wrong options) are optional. On the question side of
its Core and Truth cards a panel is drawn at the bottom of the card area, outside the card's
own HTML, in the format Memory Stages chose:

* **choice** — the answer and three wrong options as buttons (stacked one per line when they
  are sentences). A click marks it right or wrong, shows the answer, reports the score through
  the template-score seam and flips.
* **cued** — the hint (the answer with its key phrases masked, the cue field with the answer
  masked, or the answer's first letters) and a button that flips. No score: the learner (or
  Auto Flip) grades as usual — except for a spoken answer (``answer_mode = "say"``) while Auto
  Flip is not grading the card: the learner says the whole answer, shows the missing parts,
  unticks the ones they missed, and ticked/total is reported as a score.
* **produce** — a text box; Enter checks the attempt (:meth:`.quiz.AnswerText.matches`, an
  exact match after normalising: a typo is wrong), the score is staged and the card flips.
  Enter on an empty box is "I don't know". A card whose own front already has Anki's
  ``{{type:...}}`` box gets no second box: Typing Accuracy measures that one. A spoken answer
  gets no box: the panel asks to say the answer, then to show it, and nothing is measured.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from typing import Any, Optional

from omnia.core.language.i18n import Text, tr
from omnia.core.reviewer.voice_input import CHOICE, TEXT, Expectation
from omnia.plugins.reviewing.word_mastery.domain.formats import (
    RecallFormat,
    SupportedFormats,
)
from omnia.plugins.reviewing.word_mastery.domain.overlay.quiz import (
    DISTRACTOR_COUNT,
    AnswerText,
    ChoiceList,
    CueMasker,
    PhraseCue,
    ScopedPool,
    is_sentence,
    seeded_order,
)
from omnia.plugins.reviewing.word_mastery.domain.overlay.spec import OverlaySpec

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
    "say": Text(
        "Say the answer out loud, then show it", "Nói to câu trả lời, rồi xem đáp án"
    ),
    "show_parts": Text("Show the missing parts", "Xem các phần còn thiếu"),
    "mark": Text(
        "Untick the parts you did not say", "Bỏ chọn những phần bạn chưa nói được"
    ),
    "done": Text("Done", "Xong"),
    "said_it": Text("I said it", "Tôi đã nói được"),
}

#: What the panel draws (``OverlayQuestion.panel``): the one value the page switches on.
PANEL_CHOICE = "choice"
PANEL_HINT = "hint"
PANEL_SELF_MARK = "self_mark"
PANEL_TYPE = "type"
PANEL_SAY = "say"
#: The panels that measure the answer (and so report a score and hold Auto Flip).
SCORED_PANELS = frozenset({PANEL_CHOICE, PANEL_SELF_MARK, PANEL_TYPE})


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
        phrases: Cued only: the key phrases masked in ``cue``, in answer order.
        self_mark: Cued only: the learner marks which parts they said, and that is scored.
        spoken: The note type's answers are said aloud (produce draws no box).
        stack: Choice only: the options are sentences, shown one per line.
    """

    kind: RecallFormat
    card_id: int
    answer: AnswerText
    options: tuple[str, ...] = ()
    cue: str = ""
    fill_type_box: bool = False
    phrases: tuple[str, ...] = ()
    self_mark: bool = False
    spoken: bool = False
    stack: bool = False

    @property
    def panel(self) -> str:
        """What is drawn: a ``PANEL_*`` value, derived once from the format and the mode.

        ``choice``; ``hint`` (a plain cue) or ``self_mark`` (a spoken cue the learner
        marks); ``type`` (a typing box) or ``say`` (a prompt to say a spoken answer).
        """
        if self.kind is RecallFormat.CHOICE:
            return PANEL_CHOICE
        if self.kind is RecallFormat.CUED:
            return PANEL_SELF_MARK if self.self_mark else PANEL_HINT
        return PANEL_SAY if self.spoken else PANEL_TYPE

    @property
    def voice_expectation(self) -> Optional[Expectation]:
        """What answers the panel when it is said aloud (the voice input seam), or None.

        A choice is picked by its number, letter or words, in the order shown; a typing box
        takes the words, checked as if typed. A cue and a prompt to say the answer have
        nothing to fill: a spoken answer there is checked as speech.
        """
        if self.panel == PANEL_CHOICE:
            return Expectation(CHOICE, self.options)
        if self.panel == PANEL_TYPE:
            return Expectation(TEXT)
        return None

    @property
    def reports_score(self) -> bool:
        """The panel measures the answer: a choice, a self-marked cue or a typed attempt.

        A plain cue and a spoken produce leave the grade to the learner (or Auto Flip).
        """
        return self.panel in SCORED_PANELS

    def payload(self) -> dict[str, Any]:
        """The JSON object ``window.omniaOverlay.render`` draws (it switches on ``panel``).

        A typing box carries no answer: the attempt is checked on the Python side, which
        sends the answer back with the result. A cue carries it only when the learner marks
        it (the panel reveals it to be marked against); its ``phrases`` are then the parts to
        tick, or one "I said it" part when no key phrase was masked.
        """
        panel = self.panel
        out: dict[str, Any] = {
            "panel": panel,
            "kind": self.kind.value,
            "card_id": self.card_id,
            "flip_ms": FLIP_DELAY_MS,
            "fill_type_box": self.fill_type_box,
            "labels": {key: tr(label) for key, label in LABELS.items()},
        }
        if panel == PANEL_CHOICE:
            out["options"] = list(self.options)
            out["correct"] = self.options.index(self.answer.shown)
            out["answer"] = self.answer.shown
            out["stack"] = self.stack
        elif panel in (PANEL_HINT, PANEL_SELF_MARK):
            out["cue"] = self.cue
        if panel == PANEL_SELF_MARK:
            out["answer"] = self.answer.shown
            out["phrases"] = list(self.phrases) or [tr(LABELS["said_it"])]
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
    phrase_cue: PhraseCue = field(default_factory=PhraseCue)

    def build(
        self,
        spec: OverlaySpec,
        fmt: RecallFormat,
        fields: Mapping[str, str],
        *,
        card_id: int,
        seed: str,
        pool: Optional[ScopedPool] = None,
        supported: Optional[SupportedFormats] = None,
        typed_fields: tuple[str, ...] = (),
        hands_free: bool = False,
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
            hands_free: Auto Flip grades the card by timer: a spoken cue is then a plain cue
                (prompt, pause, answer), never a panel waiting to be marked.

        None when there is no answer to ask (an empty answer field), and for produce on a card
        with its own typing box (that box is the question, in either answer mode).
        """
        answer = AnswerText(
            fields.get(spec.answer_field, ""), split_long=not spec.spoken
        )
        if answer.is_empty:
            return None
        question = OverlayQuestion(
            fmt,
            card_id,
            answer,
            fill_type_box=spec.answer_field in typed_fields,
            spoken=spec.spoken,
        )
        if fmt is RecallFormat.CHOICE:
            wrong = self._distractors(spec, answer, fields, seed, pool)
            if len(wrong) == DISTRACTOR_COUNT:
                options = seeded_order([answer.shown, *wrong], f"{seed}:order")
                stack = any(is_sentence(option) for option in options)
                return replace(question, options=tuple(options), stack=stack)
            fmt = self._fallback(supported or SupportedFormats())
            question = replace(question, kind=fmt)
        if fmt is RecallFormat.PRODUCE:
            return None if typed_fields else question
        cue, phrases = self._cue(spec, answer, fields)
        return replace(
            question,
            cue=cue,
            phrases=phrases,
            self_mark=spec.spoken and not hands_free,
        )

    @staticmethod
    def _distractors(
        spec: OverlaySpec,
        answer: AnswerText,
        fields: Mapping[str, str],
        seed: str,
        pool: Optional[ScopedPool],
    ) -> list[str]:
        """Written options first (seeded), topped up from ``pool`` when there are too few.

        The pool is scoped by the note's group and distinct values: same group first, never
        the same distinct value.
        """
        written = ChoiceList.parse(fields.get(spec.choices_field, "")) or []
        chosen = seeded_order(ChoiceList.without_answer(written, answer), seed)
        chosen = chosen[:DISTRACTOR_COUNT]
        missing = DISTRACTOR_COUNT - len(chosen)
        if missing and pool is not None:
            chosen += pool.pick(
                answer,
                seed,
                count=missing,
                exclude=chosen,
                group=_value(fields, spec.group_field),
                distinct=_value(fields, spec.distinct_field),
            )
        return chosen

    @staticmethod
    def _fallback(supported: SupportedFormats) -> RecallFormat:
        rest = supported.formats - {RecallFormat.CHOICE}
        if not rest:
            return RecallFormat.CUED
        return SupportedFormats(frozenset(rest)).fit(RecallFormat.CHOICE)

    def _cue(
        self, spec: OverlaySpec, answer: AnswerText, fields: Mapping[str, str]
    ) -> tuple[str, tuple[str, ...]]:
        """The hint and the key phrases masked in it, by the first source that has one.

        The answer with its key phrases masked; else the cue field with the answer masked;
        else the answer's first letters.
        """
        listed = ChoiceList.parse(_value(fields, spec.cue_phrases_field)) or []
        if listed:
            masked, phrases = self.phrase_cue.mask(answer, listed)
            if phrases:
                return masked, phrases
        hint = _value(fields, spec.cue_field)
        if not hint or spec.cue_field == spec.answer_field:
            return answer.letter_cue(), ()
        return self.masker.mask(hint, answer), ()


def _value(fields: Mapping[str, str], name: str) -> str:
    """The plain text of field ``name`` (empty when no field is named or it is missing)."""
    return fields.get(name, "").strip() if name else ""
