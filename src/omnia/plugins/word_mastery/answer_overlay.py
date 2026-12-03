"""The answer overlay at review time: what to draw on the card on screen, and the typed check.

The Anki-facing half of :mod:`.overlay` (which decides what to ask, headless). One
:class:`AnswerOverlay` lives for one enable of the plugin: it reads the note's fields and the
card's front through ``anki_compat``, keeps the question it drew, and reads each note type's
answers once per review session for the automatic distractors. Grading stays with the plugin:
a typed check hands back the :class:`~.grading.TemplateScore` for the plugin to stage.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from typing import Any, Optional

from omnia.core import anki_compat
from omnia.core.lang.text import strip_markup
from omnia.core.logging import get_logger
from omnia.plugins.word_mastery.grading import TemplateScore
from omnia.plugins.word_mastery.logic import (
    MasteryReport,
    NoteTypeRoles,
    RecallFormat,
    SupportedFormats,
)
from omnia.plugins.word_mastery.overlay import (
    CLEAR_JS,
    OverlayBuilder,
    OverlayQuestion,
    OverlaySpec,
)

logger = get_logger()


class AnswerOverlay:
    """Draws the overlay for the enabled note types that name an answer field."""

    def __init__(
        self,
        specs: Mapping[str, OverlaySpec],
        roles: Mapping[str, NoteTypeRoles],
        supported: Mapping[str, SupportedFormats],
        report: Callable[[Any], MasteryReport],
        builder: Optional[OverlayBuilder] = None,
    ) -> None:
        """Set up for one enable.

        Args:
            specs: Per note type, its overlay settings (only the active ones are kept).
            roles: Per enabled note type, its card types' roles.
            supported: Per enabled note type, the formats its cards can show.
            report: The plugin's report of a card (stage, format, reps), shared with
                ``window.omniaMastery`` so both say the same thing about one showing.
            builder: Decides what to ask (injected in tests).
        """
        self._specs = {name: spec for name, spec in specs.items() if spec.active}
        self._roles = roles
        self._supported = supported
        self._report = report
        self._builder = builder or OverlayBuilder()
        self._question: Optional[OverlayQuestion] = None
        self._pools: dict[tuple[str, str], list[tuple[int, str]]] = {}

    @property
    def active(self) -> bool:
        """At least one note type draws the overlay."""
        return bool(self._specs)

    def question_js(self, card: Any) -> Optional[str]:
        """Question side (a web injector provider): draw the panel, or clear a stale one.

        On any failure the panel is cleared and the card shows as it would without it.
        """
        self._question = None
        if card is None:
            return None
        try:
            question = self._build(card)
        except Exception:
            logger.exception("word_mastery: could not build the answer overlay")
            return CLEAR_JS
        if question is None:
            return CLEAR_JS
        self._question = question
        return question.render_js()

    def scores(self, card: Any) -> bool:
        """A quiz whose answer will be scored is drawn on ``card``."""
        question = self._question
        return (
            card is not None
            and question is not None
            and question.card_id == int(card.id)
            and question.reports_score
        )

    def check_typed(
        self, card: Any, data: Mapping[str, Any]
    ) -> tuple[Optional[TemplateScore], dict[str, Any]]:
        """Compare a typed attempt for ``card`` with its answer.

        Returns:
            The score to stage and the reply's ``correct``/``answer``; or None and an error
            reply when no box was drawn on ``card`` or the message is malformed.
        """
        question = self._question
        typed = data.get("typed")
        if (
            question is None
            or question.card_id != int(card.id)
            or question.kind is not RecallFormat.PRODUCE
        ):
            return None, {"ok": False, "error": "no typed question on this card"}
        if not isinstance(typed, str):
            return None, {"ok": False, "error": "invalid answer"}
        correct = question.answer.matches(typed)
        score = TemplateScore.parse(
            {
                "correct": int(correct),
                "total": 1,
                "elapsed_ms": data.get("elapsed_ms", 0),
                "card_id": data.get("card_id"),
            }
        )
        if score is None:
            return None, {"ok": False, "error": "invalid answer"}
        return score, {"correct": correct, "answer": question.answer.shown}

    def forget(self) -> None:
        """Leaving the reviewer: the drawn question and the distractor pools go.

        Notes added or edited meanwhile are read again next session.
        """
        self._question = None
        self._pools.clear()

    def _build(self, card: Any) -> Optional[OverlayQuestion]:
        note_type = anki_compat.card_note_type_name(card)
        spec = self._specs.get(note_type)
        roles = self._roles.get(note_type)
        if spec is None or roles is None:
            return None
        if not spec.applies_to(anki_compat.card_template_name(card), roles):
            return None
        report = self._report(card)
        wanted = spec.fields()
        fields = {
            name: strip_markup(value)
            for name, value in anki_compat.card_note_fields(card).items()
            if name in wanted
        }
        pool: Iterable[str] = ()
        if report.format is RecallFormat.CHOICE:
            nid = int(card.nid)
            pool = (
                text
                for owner, text in self._pool(note_type, spec.answer_field)
                if owner != nid
            )
        front, _back = anki_compat.card_template_sources(card)
        return self._builder.build(
            spec,
            report.format,
            fields,
            card_id=int(card.id),
            seed=f"{int(card.id)}:{report.reps}",
            pool=pool,
            supported=self._supported.get(note_type),
            type_box="{{type:" in front,
        )

    def _pool(self, note_type: str, field: str) -> list[tuple[int, str]]:
        """Every note's ``field`` of ``note_type`` as ``(note id, plain text)``, read once."""
        key = (note_type, field)
        if key not in self._pools:
            rows = anki_compat.note_type_field_values(note_type, [field])
            self._pools[key] = [
                (nid, strip_markup(values.get(field, ""), keep_line_breaks=False))
                for nid, values in rows
            ]
        return self._pools[key]
