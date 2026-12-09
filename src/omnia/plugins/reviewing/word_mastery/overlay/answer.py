"""The answer panel at review time: what to draw on the card on screen, and a pick's grade.

The Anki-facing half of :mod:`.builder` (which decides what to ask, headless). One
:class:`AnswerOverlay` lives for one enable of the plugin: it reads the note's fields through
``anki_compat``, keeps the question it drew, and indexes each note type's answers (with their
group and distinct values) once per review session for the automatic distractors. Grading
stays with the plugin: a pick hands back a :class:`~..stages.grading.ChoicePick` for the plugin
to stage.

It also owns the panel's web assets (``gui/reviewing/word_mastery/web/overlay.{css,js}``), so
nothing else in the plugin has to read them.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from typing import Any, Optional

import omnia.gui.reviewing.word_mastery as _wm_gui
from omnia.core.components.logs import get_logger
from omnia.core.language.notes.text import strip_markup
from omnia.core.system import anki_compat
from omnia.gui.shell.kit.assets import read_asset
from omnia.plugins.reviewing.word_mastery.overlay.builder import (
    PANEL_CHOICE,
    PANEL_SELF_MARK,
    OverlayBuilder,
    OverlayQuestion,
)
from omnia.plugins.reviewing.word_mastery.quiz import ScopedPool
from omnia.plugins.reviewing.word_mastery.stages.forms import AnswerForm, ShowPlan
from omnia.plugins.reviewing.word_mastery.stages.grading import (
    ChoicePick,
    TemplateScore,
)
from omnia.plugins.reviewing.word_mastery.stages.template_spec import NoteTypeSetup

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
    """Draws the panel for the card templates that ask for an answer."""

    def __init__(
        self,
        setups: Mapping[str, NoteTypeSetup],
        plan_for: Callable[[Any], Optional[ShowPlan]],
        builder: Optional[OverlayBuilder] = None,
        hands_free: Callable[[Any], bool] = lambda _card: False,
    ) -> None:
        """Set up for one enable.

        Args:
            setups: Per enabled note type, its setup (only those asking somewhere are kept).
            plan_for: The plugin's plan of a card's showing, shared with the renderer so both
                say the same thing about one showing.
            builder: Decides what to ask (injected in tests).
            hands_free: Whether a timer will turn the card's question over (Auto Flip in its
                Auto mode): a spoken cue is then a plain hint, never a panel to mark.
        """
        self._setups = {
            name: setup
            for name, setup in setups.items()
            if any(spec.asks for spec in setup.templates.values())
        }
        self._plan_for = plan_for
        self._builder = builder or OverlayBuilder()
        self._hands_free = hands_free
        self._question: Optional[OverlayQuestion] = None
        self._pools: dict[tuple[str, tuple[str, str, str]], ScopedPool] = {}

    @property
    def active(self) -> bool:
        """At least one card template asks for an answer."""
        return bool(self._setups)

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
        """A panel whose answer is graded is drawn on ``card`` (a choice, a self-mark)."""
        question = self._drawn_on(card)
        return question is not None and question.reports_score

    def self_marks(self, card: Any) -> bool:
        """A self-marked cue is drawn on ``card``."""
        question = self._drawn_on(card)
        return question is not None and question.panel == PANEL_SELF_MARK

    def shows(self, card: Any) -> bool:
        """A panel is drawn on ``card`` (any form)."""
        return self._drawn_on(card) is not None

    def pick(self, card: Any, index: int) -> Optional[ChoicePick]:
        """The option at ``index`` picked on ``card``'s choice; None when none is drawn there.

        An index that is no option (``-1``: "I don't know") is a wrong pick.
        """
        question = self._drawn_on(card)
        if question is None or question.panel != PANEL_CHOICE:
            return None
        return ChoicePick(int(card.id), index == question.correct_index)

    def _drawn_on(self, card: Any) -> Optional[OverlayQuestion]:
        question = self._question
        if card is None or question is None or question.card_id != int(card.id):
            return None
        return question

    def forget(self) -> None:
        """Leaving the reviewer: the drawn question and the distractor pools go.

        Notes added or edited meanwhile are read again next session.
        """
        self._question = None
        self._pools.clear()

    def warm(self) -> None:
        """Index every asking template's answers off the main thread, ready for review.

        Reading and indexing 100 000 answers takes a few hundred milliseconds; done here (on
        enable, and after each review session for the next one) a choice card only picks from
        a ready pool. A pool that is not ready when needed is still built on the spot.
        """
        for name, setup in self._setups.items():
            for fields in {s.pool_fields() for s in setup.templates.values() if s.asks}:
                self._warm_one(name, fields)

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
        if note_type not in self._setups:
            return None
        plan = self._plan_for(card)
        if plan is None or plan.form is None:
            return None
        front, back = anki_compat.card_template_sources(card)
        if TemplateScore.reported_by(front + back):
            # The card's template runs its own quiz and reports it: a second one would ask
            # twice and two scores would race for the grade.
            return None
        wanted = plan.spec.fields()
        fields = {
            name: strip_markup(value)
            for name, value in anki_compat.card_note_fields(card).items()
            if name in wanted
        }
        pool = None
        if plan.form is AnswerForm.CHOICE:
            pool = self._pool(note_type, plan.spec.pool_fields())
        return self._builder.build(
            plan,
            fields,
            pool=pool,
            typed_box=anki_compat.card_has_typing_box(card),
            hands_free=self._hands_free(card),
        )

    def _pool(self, note_type: str, fields: tuple[str, str, str]) -> ScopedPool:
        """``note_type``'s answers: the warmed pool, else built now (once).

        Args:
            fields: The answer, group and distinct field names (``TemplateSpec.pool_fields``).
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
