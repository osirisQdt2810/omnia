"""The answer overlay at review time: what to draw on the card on screen, and the typed check.

The Anki-facing half of :mod:`.builder` (which decides what to ask, headless). One
:class:`AnswerOverlay` lives for one enable of the plugin: it reads the note's fields and the
card's template through ``anki_compat``, keeps the question it drew, and indexes each note
type's answers (with their group and distinct values) once per review session for the automatic
distractors. Grading stays with the
plugin: a typed check hands back the :class:`~..stages.grading.TemplateScore` for the plugin to stage.

It also owns the panel's web assets (``gui/reviewing/word_mastery/web/overlay.{css,js}``), so nothing
else in the plugin has to read them.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from typing import Any, Optional

import omnia.gui.reviewing.word_mastery as _wm_gui
from omnia.core.components.logs import get_logger
from omnia.core.language.notes.card_template import type_answer_fields
from omnia.core.language.notes.text import strip_markup
from omnia.core.system import anki_compat
from omnia.gui.shell.kit.assets import read_asset
from omnia.plugins.reviewing.word_mastery.overlay.builder import (
    PANEL_TYPE,
    OverlayBuilder,
    OverlayQuestion,
)
from omnia.plugins.reviewing.word_mastery.overlay.spec import OverlaySpec
from omnia.plugins.reviewing.word_mastery.quiz import ScopedPool
from omnia.plugins.reviewing.word_mastery.stages.formats import (
    RecallFormat,
    SupportedFormats,
)
from omnia.plugins.reviewing.word_mastery.stages.grading import TemplateScore
from omnia.plugins.reviewing.word_mastery.stages.memory import MasteryReport
from omnia.plugins.reviewing.word_mastery.stages.roles import NoteTypeRoles

logger = get_logger()

# What makes a field value more than plain text: markup, an entity, a media/AV tag, a cloze, or
# an invisible formatting character. A value with none of these is its own plain text.
_MARKUP = re.compile(r"[<&\[{\u00ad\u200b-\u200d\u2060\ufeff]")

OVERLAY_CSS = read_asset(_wm_gui.__file__, "web", "overlay.css")
#: Defines ``window.omniaOverlay`` once per page; injected on both sides before the per-card JS.
OVERLAY_LIB_JS = read_asset(_wm_gui.__file__, "web", "overlay.js")
CLEAR_JS = "window.omniaOverlay && window.omniaOverlay.clear();"
#: The feature was switched off: the panel, its stylesheet and the library all go.
REMOVE_JS = "window.omniaOverlay && window.omniaOverlay.remove();"


class AnswerOverlay:
    """Draws the overlay for the enabled note types that name an answer field."""

    def __init__(
        self,
        specs: Mapping[str, OverlaySpec],
        roles: Mapping[str, NoteTypeRoles],
        supported: Mapping[str, SupportedFormats],
        report: Callable[[Any], MasteryReport],
        builder: Optional[OverlayBuilder] = None,
        hands_free: Callable[[Any], bool] = lambda _card: False,
    ) -> None:
        """Set up for one enable.

        Args:
            specs: Per note type, its overlay settings (only the active ones are kept).
            roles: Per enabled note type, its card types' roles.
            supported: Per enabled note type, the formats its cards can show.
            report: The plugin's report of a card (stage, format, reps), shared with
                ``window.omniaMastery`` so both say the same thing about one showing.
            builder: Decides what to ask (injected in tests).
            hands_free: Whether a timer will turn the card's question over (Auto Flip in its
                Auto mode): a spoken cue is then a plain hint, never a panel to mark.
        """
        self._specs = {name: spec for name, spec in specs.items() if spec.active}
        self._roles = roles
        self._supported = supported
        self._report = report
        self._builder = builder or OverlayBuilder()
        self._hands_free = hands_free
        self._question: Optional[OverlayQuestion] = None
        self._pools: dict[tuple[str, tuple[str, str, str]], ScopedPool] = {}

    @property
    def active(self) -> bool:
        """At least one note type draws the overlay."""
        return bool(self._specs)

    @property
    def question(self) -> Optional[OverlayQuestion]:
        """The question drawn on the card on screen, if any."""
        return self._question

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

    def shows(self, card: Any) -> bool:
        """A panel is drawn on ``card`` (any format)."""
        question = self._question
        return (
            card is not None
            and question is not None
            and question.card_id == int(card.id)
        )

    def check_typed(
        self, card: Any, data: Mapping[str, Any]
    ) -> tuple[Optional[TemplateScore], dict[str, Any]]:
        """Compare a typed attempt for ``card`` with its answer.

        An empty attempt is "I don't know": scored 0 of 1, like a wrong one.

        Returns:
            The score to stage and the reply's ``correct``/``answer``; or None and an error
            reply when no box was drawn on ``card`` (a spoken answer has none) or the message
            is malformed.
        """
        question = self._question
        typed = data.get("typed")
        if (
            question is None
            or question.card_id != int(card.id)
            or question.panel != PANEL_TYPE
        ):
            # An "error" here is read by the overlay's script (it unlocks the box), never shown.
            return None, {
                "ok": False,
                "error": "no typed question on this card",  # i18n: keep
            }
        if not isinstance(typed, str):
            return None, {"ok": False, "error": "invalid answer"}  # i18n: keep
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
            return None, {"ok": False, "error": "invalid answer"}  # i18n: keep
        return score, {"correct": correct, "answer": question.answer.shown}

    def forget(self) -> None:
        """Leaving the reviewer: the drawn question and the distractor pools go.

        Notes added or edited meanwhile are read again next session.
        """
        self._question = None
        self._pools.clear()

    def warm(self) -> None:
        """Index every overlay note type's answers off the main thread, ready for review.

        Reading and indexing 100 000 answers takes a few hundred milliseconds; done here (on
        enable, and after each review session for the next one) a choice card only picks from
        a ready pool. A pool that is not ready when needed is still built on the spot.
        """
        for name, spec in self._specs.items():
            self._warm_one(name, spec.pool_fields())

    def _warm_one(self, note_type: str, fields: tuple[str, str, str]) -> None:
        key = (note_type, fields)

        def store(pool: ScopedPool) -> None:
            self._pools.setdefault(key, pool)

        def failed(exc: Exception) -> None:
            logger.warning(
                "word_mastery: could not index the overlay's answers: %s", exc
            )

        anki_compat.run_in_background(
            lambda: _read_pool(note_type, fields), on_success=store, on_failure=failed
        )

    def _build(self, card: Any) -> Optional[OverlayQuestion]:
        note_type = anki_compat.card_note_type_name(card)
        spec = self._specs.get(note_type)
        roles = self._roles.get(note_type)
        if spec is None or roles is None:
            return None
        if not spec.applies_to(anki_compat.card_template_name(card), roles):
            return None
        front, back = anki_compat.card_template_sources(card)
        if TemplateScore.reported_by(front + back):
            # The card's template runs its own quiz and reports it: a second one would ask
            # twice and two scores would race for the grade.
            return None
        report = self._report(card)
        wanted = spec.fields()
        fields = {
            name: strip_markup(value)
            for name, value in anki_compat.card_note_fields(card).items()
            if name in wanted
        }
        pool = None
        if report.format is RecallFormat.CHOICE:
            pool = self._pool(note_type, spec.pool_fields())
        return self._builder.build(
            spec,
            report.format,
            fields,
            card_id=int(card.id),
            seed=f"{int(card.id)}:{report.reps}",
            pool=pool,
            supported=self._supported.get(note_type),
            typed_fields=tuple(type_answer_fields(front)),
            hands_free=self._hands_free(card),
        )

    def _pool(self, note_type: str, fields: tuple[str, str, str]) -> ScopedPool:
        """``note_type``'s answers: the warmed pool, else built now (once).

        Args:
            fields: The answer, group and distinct field names (:meth:`OverlaySpec.pool_fields`).
        """
        key = (note_type, fields)
        if key not in self._pools:
            self._pools[key] = _read_pool(note_type, fields)
        return self._pools[key]


def _plain(value: str) -> str:
    """``value`` as one line of plain text; :func:`strip_markup` only when it has markup.

    Most answer fields are plain words, and the pool reads every note of a note type on the
    main thread: skipping the markup pass for them is most of the build time.
    """
    if _MARKUP.search(value):
        return strip_markup(value, keep_line_breaks=False)
    return " ".join(value.split())


def _read_pool(note_type: str, fields: tuple[str, str, str]) -> ScopedPool:
    """Read and index ``note_type``'s answers with their group and distinct values.

    Any thread the collection allows. ``fields`` is ``(answer, group, distinct)``; an unnamed
    group or distinct field is not read and reads as empty.
    """
    answer, group, distinct = fields
    named = list(dict.fromkeys(name for name in fields if name))
    rows = anki_compat.note_type_field_values(note_type, named)

    def value(values: Mapping[str, str], name: str) -> str:
        return _plain(values.get(name, "")) if name else ""

    return ScopedPool(
        (value(values, answer), value(values, group), value(values, distinct))
        for _nid, values in rows
    )
