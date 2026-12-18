"""The answer panel at review time: what to draw on the card on screen, and a pick's grade.

The Anki-facing half of :mod:`.builder` (which decides what to ask, headless). One
:class:`AnswerOverlay` lives for one enable of the plugin: it reads the note's fields through
``anki_compat``, keeps the question it drew, and indexes each note type's answers (with their
group and distinct values) once per review session for the automatic distractors. A pick hands
back a :class:`~.pick.ChoicePick` for the plugin to publish; Memory Stages grades nothing.

It also owns the panel's web assets (``gui/reviewing/word_mastery/web/overlay.{css,js}``), so
nothing else in the plugin has to read them.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any, Optional

import omnia.gui.reviewing.word_mastery as _wm_gui
from omnia.core.components.logs import get_logger
from omnia.core.reviewer.answer_events import reports_quiz
from omnia.core.system import anki_compat
from omnia.gui.shell.kit.assets import read_asset
from omnia.plugins.reviewing.word_mastery.extraction import ItemReader
from omnia.plugins.reviewing.word_mastery.overlay.builder import (
    PANEL_CHOICE,
    OverlayBuilder,
    OverlayQuestion,
)
from omnia.plugins.reviewing.word_mastery.overlay.pick import ChoicePick
from omnia.plugins.reviewing.word_mastery.overlay.pools import PoolSource
from omnia.plugins.reviewing.word_mastery.quiz import ScopedPool
from omnia.plugins.reviewing.word_mastery.stages.forms import AnswerForm
from omnia.plugins.reviewing.word_mastery.stages.plan import ShowPlan
from omnia.plugins.reviewing.word_mastery.stages.template_spec import NoteTypeSetup

logger = get_logger()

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
        reader: Optional[ItemReader] = None,
    ) -> None:
        """Set up for one enable.

        Args:
            setups: Per enabled note type, its setup (only those asking somewhere are kept).
            plan_for: The plugin's plan of a card's showing, shared with the renderer so both
                say the same thing about one showing.
            builder: Decides what to ask (injected in tests).
            reader: Reads Level-2 targets' items for their choices' wrong options.
        """
        self._setups = {
            name: setup
            for name, setup in setups.items()
            if any(
                spec.asks or spec.level_two.active for spec in setup.templates.values()
            )
        }
        self._plan_for = plan_for
        self._builder = builder or OverlayBuilder()
        self._reader = reader or ItemReader()
        self._question: Optional[OverlayQuestion] = None
        self._pools: dict[tuple[str, PoolSource], ScopedPool] = {}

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

    def waits(self, card: Any) -> bool:
        """A panel waiting for an answer given on it is drawn on ``card`` (a choice)."""
        question = self.drawn_on(card)
        return question is not None and question.reports_score

    def shows(self, card: Any) -> bool:
        """A panel is drawn on ``card`` (any form)."""
        return self.drawn_on(card) is not None

    def pick(self, card: Any, index: int, elapsed_ms: int = 0) -> Optional[ChoicePick]:
        """The option at ``index`` picked on ``card``'s choice; None when none is drawn there.

        An index that is no option (``-1``: "I don't know") is a wrong pick.
        """
        question = self.drawn_on(card)
        if question is None or question.panel != PANEL_CHOICE:
            return None
        return ChoicePick(
            int(card.id), index == question.correct_index, max(0, int(elapsed_ms))
        )

    def drawn_on(self, card: Any) -> Optional[OverlayQuestion]:
        """The question drawn on ``card`` now, if this panel drew one there.

        What the learner was really asked: a choice too short of options was drawn as a cue.
        """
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
            for source in PoolSource.every(setup):
                self._warm_one(name, source)

    def _warm_one(self, note_type: str, source: PoolSource) -> None:
        key = (note_type, source)

        def store(pool: ScopedPool) -> None:
            self._pools.setdefault(key, pool)

        def failed(exc: Exception) -> None:
            logger.warning(
                "word_mastery: could not index the overlay's answers: %s", exc
            )

        anki_compat.run_in_background(
            lambda: source.read(note_type, self._reader),
            on_success=store,
            on_failure=failed,
        )

    def _build(self, card: Any) -> Optional[OverlayQuestion]:
        note_type = anki_compat.card_note_type_name(card)
        if note_type not in self._setups:
            return None
        plan = self._plan_for(card)
        if plan is None or not plan.asks:
            return None
        front, back = anki_compat.card_template_sources(card)
        if reports_quiz(front + back):
            # The card's template runs its own quiz and reports it: a second one would ask
            # twice and two scores would race for the grade.
            return None
        pool = None
        if AnswerForm.CHOICE in plan.forms:
            pool = self._pool(note_type, PoolSource.of(plan))
        return self._builder.build(
            plan, pool=pool, typed_box=anki_compat.card_has_typing_box(card)
        )

    def _pool(self, note_type: str, source: PoolSource) -> ScopedPool:
        """``note_type``'s answers from ``source``: the warmed pool, else built now (once)."""
        key = (note_type, source)
        if key not in self._pools:
            self._pools[key] = source.read(note_type, self._reader)
        return self._pools[key]
