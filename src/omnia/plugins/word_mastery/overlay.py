"""The answer overlay: Memory Stages asks the question itself, for any note type.

Pure (no ``aqt``/``anki`` imports): what to ask is decided here, the plugin only reads the
note's fields and hands the result to the web injector.

A note type opts in by naming its **answer field** (what the learner must recall) in its
``word_mastery.note_types`` entry; a **cue field** (a hint) and a **choices field** (wrong
options) are optional. On the question side of its Core and Truth cards a panel is drawn at the
bottom of the card area, outside the card's own HTML, in the format Memory Stages chose:

* **choice** — the answer and three wrong options as buttons. A click marks it right or wrong,
  shows the answer, reports the score through the template-score seam and flips.
* **cued** — the hint (the cue field with the answer masked, or the answer's first letters) and
  a button that flips. No score: the learner (or Auto Flip) grades as usual.
* **produce** — a text box; Enter checks the attempt (:meth:`.quiz.AnswerText.matches`), the
  score is staged and the card flips. A card whose own front already has Anki's
  ``{{type:...}}`` box gets no second box: Typing Accuracy measures that one.

Stored keys, all optional (ADR-010: absent means the default, unknown values are ignored here
and kept in storage): ``answer_field``, ``cue_field``, ``choices_field`` (field names),
``overlay`` (bool; absent: on whenever an answer field is named) and ``overlay_templates``
(``{card type: bool}``; absent: on for Core and Truth card types, off otherwise).
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field, replace
from typing import Any, Optional

import omnia.gui.word_mastery as _wm_gui
from omnia.gui.assets import read_asset
from omnia.plugins.word_mastery.logic import (
    NoteTypeRoles,
    RecallFormat,
    SupportedFormats,
)
from omnia.plugins.word_mastery.quiz import (
    DISTRACTOR_COUNT,
    AnswerText,
    ChoiceList,
    CueMasker,
    DistractorPicker,
    seeded_order,
)

#: The keys one note type's entry may carry for the overlay.
ANSWER_FIELD = "answer_field"
CUE_FIELD = "cue_field"
CHOICES_FIELD = "choices_field"
OVERLAY = "overlay"
OVERLAY_TEMPLATES = "overlay_templates"

#: How long the result stays on screen before the card flips (milliseconds).
FLIP_DELAY_MS = 1000

#: The words the panel shows. English, like every other label Omnia draws in the reviewer.
LABELS = {
    "show_answer": "Show answer",
    "check": "Check",
    "placeholder": "Type the answer, then Enter",
    "right": "Right",
    "wrong": "Not quite — the answer is",
    "hint": "Hint",
}

OVERLAY_CSS = read_asset(_wm_gui.__file__, "web", "overlay.css")
#: Defines ``window.omniaOverlay`` once per page; injected on both sides before the per-card JS.
OVERLAY_LIB_JS = read_asset(_wm_gui.__file__, "web", "overlay.js")
CLEAR_JS = "window.omniaOverlay && window.omniaOverlay.clear();"
#: The feature was switched off: the panel, its stylesheet and the library all go.
REMOVE_JS = "window.omniaOverlay && window.omniaOverlay.remove();"


def _text(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


@dataclass(frozen=True)
class OverlaySpec:
    """One note type's overlay settings, read leniently from its stored entry.

    Attributes:
        answer_field: The field holding what the learner must recall; empty: no overlay.
        cue_field: A field holding a hint; empty: the answer's first letters.
        choices_field: A field holding wrong options; empty: other notes' answers.
        switched_on: The stored ``overlay`` flag, or None when it is not stored.
        templates: Card type -> overlay on/off, for the card types the user set explicitly.
    """

    answer_field: str = ""
    cue_field: str = ""
    choices_field: str = ""
    switched_on: Optional[bool] = None
    templates: Mapping[str, bool] = field(default_factory=dict)

    @classmethod
    def of(cls, entry: Any) -> OverlaySpec:
        """Read a stored note-type entry; anything unreadable is the default."""
        if not isinstance(entry, Mapping):
            return cls()
        flag = entry.get(OVERLAY)
        stored = entry.get(OVERLAY_TEMPLATES)
        templates = (
            {k: v for k, v in stored.items() if isinstance(v, bool)}
            if isinstance(stored, Mapping)
            else {}
        )
        return cls(
            answer_field=_text(entry.get(ANSWER_FIELD)),
            cue_field=_text(entry.get(CUE_FIELD)),
            choices_field=_text(entry.get(CHOICES_FIELD)),
            switched_on=flag if isinstance(flag, bool) else None,
            templates=templates,
        )

    @property
    def active(self) -> bool:
        """An answer field is named and the overlay is not switched off."""
        return bool(self.answer_field) and self.switched_on is not False

    @staticmethod
    def default_for(template: str, roles: NoteTypeRoles) -> bool:
        """On for Core and Truth card types; off for Relation and Not used ones."""
        return roles.is_core(template) or roles.is_truth(template)

    def applies_to(self, template: str, roles: NoteTypeRoles) -> bool:
        """The overlay is drawn on ``template``'s cards."""
        if not self.active:
            return False
        explicit = self.templates.get(template)
        return explicit if explicit is not None else self.default_for(template, roles)

    def fields(self) -> list[str]:
        """The field names the overlay reads, the answer first (empty ones left out)."""
        named = (self.answer_field, self.cue_field, self.choices_field)
        return list(dict.fromkeys(name for name in named if name))


@dataclass(frozen=True)
class OverlayQuestion:
    """What the panel asks for one card.

    Attributes:
        kind: The format drawn (``cued`` when a choice could not be built).
        card_id: The card on screen; sent back with the score.
        answer: The answer.
        options: Choice only: the answer and the distractors, in display order.
        cue: Cued only: the hint.
        type_box: The card has its own ``{{type:...}}`` box (a choice click fills it in).
    """

    kind: RecallFormat
    card_id: int
    answer: AnswerText
    options: tuple[str, ...] = ()
    cue: str = ""
    type_box: bool = False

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
            "type_box": self.type_box,
            "labels": dict(LABELS),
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
    picker: DistractorPicker = field(default_factory=DistractorPicker)

    def build(
        self,
        spec: OverlaySpec,
        fmt: RecallFormat,
        fields: Mapping[str, str],
        *,
        card_id: int,
        seed: str,
        pool: Iterable[str] = (),
        supported: Optional[SupportedFormats] = None,
        type_box: bool = False,
    ) -> Optional[OverlayQuestion]:
        """The question to draw, or None for no panel.

        Args:
            spec: The note type's overlay settings.
            fmt: The format Memory Stages chose (already one the note type supports).
            fields: The note's fields as plain text, by name.
            card_id: The card on screen.
            seed: Varies options and their order per card and review (``"<card id>:<reps>"``).
            pool: Other notes' answers, for automatic distractors.
            supported: The note type's supported formats (None: all): a choice that cannot be
                built falls back to the nearest OTHER supported format (cued when only choice
                is ticked).
            type_box: The card's front has Anki's ``{{type:...}}`` box.

        None when there is no answer to ask (an empty answer field), and for produce on a card
        with its own typing box.
        """
        answer = AnswerText(fields.get(spec.answer_field, ""))
        if answer.is_empty:
            return None
        question = OverlayQuestion(fmt, card_id, answer, type_box=type_box)
        if fmt is RecallFormat.CHOICE:
            wrong = self._distractors(spec, answer, fields, seed, pool)
            if len(wrong) == DISTRACTOR_COUNT:
                options = seeded_order([answer.shown, *wrong], f"{seed}:order")
                return replace(question, options=tuple(options))
            fmt = self._fallback(supported or SupportedFormats())
            question = replace(question, kind=fmt)
        if fmt is RecallFormat.PRODUCE:
            return None if type_box else question
        return replace(question, cue=self._cue(spec, answer, fields))

    def _distractors(
        self,
        spec: OverlaySpec,
        answer: AnswerText,
        fields: Mapping[str, str],
        seed: str,
        pool: Iterable[str],
    ) -> list[str]:
        """Written options first (seeded), topped up from ``pool`` when there are too few."""
        written = ChoiceList.parse(fields.get(spec.choices_field, "")) or []
        chosen = seeded_order(ChoiceList.without_answer(written, answer), seed)
        chosen = chosen[:DISTRACTOR_COUNT]
        missing = DISTRACTOR_COUNT - len(chosen)
        if missing:
            picker = replace(self.picker, count=missing)
            chosen += picker.pick(answer, pool, seed, exclude=chosen)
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
