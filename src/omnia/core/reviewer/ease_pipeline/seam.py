"""The Anki glue of the ease pipeline: :class:`EasePipeline`, which owns the one wrap.

It keeps the registered transformers, describers, score adjusters and status listeners, folds a
card's requested ease through :func:`~.fold.trace_ease` and patches ``Reviewer._answerCard``
exactly once (ADR-003).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Optional

from omnia.core.reviewer.ease_pipeline.fold import (
    EASE_MAX,
    EaseDecision,
    EaseTransformer,
    _accepts_apply,
    _Entry,
    trace_ease,
)
from omnia.core.reviewer.ease_pipeline.status import (
    GraderDescriber,
    GraderSlot,
    GraderStatus,
)
from omnia.core.system import anki_compat

# A score adjuster: ``(card, score 0..1) -> new score | None`` (None: leave it unchanged).
ScoreAdjuster = Callable[[Any, float], Optional[float]]


@dataclass(order=True)
class _Adjuster:
    priority: int
    plugin_id: str
    fn: ScoreAdjuster = field(compare=False)


@dataclass(order=True)
class _Describer:
    priority: int
    plugin_id: str
    fn: GraderDescriber = field(compare=False)


class EasePipeline:
    """Owns the single ``Reviewer._answerCard`` wrap and the ordered transformer set."""

    def __init__(self) -> None:
        self._entries: dict[str, _Entry] = {}
        self._describers: dict[str, _Describer] = {}
        self._adjusters: dict[str, _Adjuster] = {}
        self._listeners: dict[str, Callable[[], None]] = {}
        self._last_decision: Optional[EaseDecision] = None
        self._installed = False
        self._orig: Optional[Callable[..., Any]] = None

    # --- registration (used by feature plugins via the context) --------------------
    def add_transformer(
        self,
        plugin_id: str,
        fn: EaseTransformer,
        priority: int = 100,
    ) -> None:
        """Register (or replace) ``plugin_id``'s ease transformer at ``priority``.

        Args:
            plugin_id: The owning plugin; one transformer per plugin.
            fn: ``(card, ease[, apply=]) -> ease | None``.
            priority: Lower runs earlier.
        """
        self._entries[plugin_id] = _Entry(priority, plugin_id, fn, _accepts_apply(fn))

    def remove_transformer(self, plugin_id: str) -> None:
        """Remove ``plugin_id``'s transformer if present (safe if absent)."""
        self._entries.pop(plugin_id, None)

    def has_transformers(self) -> bool:
        """Return True if any transformer is currently registered."""
        return bool(self._entries)

    def grader_order(self) -> tuple[GraderSlot, ...]:
        """Every registered grader in the order the grade is decided; read-only.

        A feature with a transformer is listed at its transformer's priority; one with only a
        describer, at the describer's. Ties break on the plugin id, as the fold itself does.
        Only features currently registered appear, so a switched-off grader is absent.
        """
        slots = {
            plugin_id: GraderSlot(plugin_id, describer.priority, False)
            for plugin_id, describer in self._describers.items()
        }
        for plugin_id, entry in self._entries.items():
            slots[plugin_id] = GraderSlot(plugin_id, entry.priority, True)
        return tuple(
            sorted(slots.values(), key=lambda slot: (slot.priority, slot.plugin_id))
        )

    # --- score adjusters (folded by the measuring graders, ADR-092) -------------------
    def add_score_adjuster(
        self, plugin_id: str, fn: ScoreAdjuster, priority: int = 100
    ) -> None:
        """Register (or replace) ``plugin_id``'s score adjuster; folded in ``priority`` order."""
        self._adjusters[plugin_id] = _Adjuster(priority, plugin_id, fn)

    def remove_score_adjuster(self, plugin_id: str) -> None:
        """Remove ``plugin_id``'s score adjuster if present (safe if absent)."""
        self._adjusters.pop(plugin_id, None)

    def adjust_score(self, card: Any, score: float) -> float:
        """``score`` (0..1) after every adjuster, in priority order, clamped to 0..1.

        A measuring grader calls this before it maps its score to a band, and carries the
        result as its :class:`MeasuredEase` score. An adjuster returning None leaves the score
        as it is; one that raises is logged and skipped, so a bug in one feature never costs
        the grade.
        """
        value = max(0.0, min(1.0, float(score)))
        for adjuster in sorted(self._adjusters.values()):
            try:
                result = adjuster.fn(card, value)
            except Exception:
                from omnia.core.components.logs import get_logger

                get_logger().exception(
                    "ease pipeline: %s score adjuster failed", adjuster.plugin_id
                )
                continue
            if result is not None:
                value = max(0.0, min(1.0, float(result)))
        return value

    # --- description (what each grader will do to the card on screen) ---------------
    def add_describer(
        self, plugin_id: str, fn: GraderDescriber, priority: int = 100
    ) -> None:
        """Register (or replace) ``plugin_id``'s describer; listed in ``priority`` order.

        A transformer's owner passes its transformer's priority, so the list reads in the
        order the grade is decided. A feature that presses a button rather than rewriting one
        (Auto Flip) has no transformer and registers a describer alone.
        """
        self._describers[plugin_id] = _Describer(priority, plugin_id, fn)

    def remove_describer(self, plugin_id: str) -> None:
        """Remove ``plugin_id``'s describer if present (safe if absent)."""
        self._describers.pop(plugin_id, None)

    def describe_all(self, card: Any) -> list[GraderStatus]:
        """Every registered describer's status for ``card``, in priority order.

        A describer returning None is left out; one that raises is logged and left out, so a
        bug in one feature's explanation cannot hide every other's.
        """
        statuses: list[GraderStatus] = []
        for describer in sorted(self._describers.values()):
            try:
                status = describer.fn(card)
            except Exception:
                from omnia.core.components.logs import get_logger

                get_logger().exception(
                    "ease pipeline: %s describer failed", describer.plugin_id
                )
                continue
            if status is not None:
                statuses.append(status)
        return statuses

    def add_status_listener(self, plugin_id: str, fn: Callable[[], None]) -> None:
        """Call ``fn`` whenever a feature announces its description changed."""
        self._listeners[plugin_id] = fn

    def remove_status_listener(self, plugin_id: str) -> None:
        """Stop calling ``plugin_id``'s listener (safe if absent)."""
        self._listeners.pop(plugin_id, None)

    def announce_status_change(self) -> None:
        """Tell the listeners a description changed after the card was drawn.

        Called by a feature whose grade lands late (a typed answer measured over ``pycmd``,
        a template's quiz score) or whose runtime state flips (Auto Flip's Ctrl+J). Each
        listener runs isolated: the caller is usually a ``pycmd`` handler that grades a card.
        """
        for plugin_id, fn in list(self._listeners.items()):
            try:
                fn()
            except Exception:
                from omnia.core.components.logs import get_logger

                get_logger().exception(
                    "ease pipeline: %s status listener failed", plugin_id
                )

    @property
    def last_decision(self) -> Optional[EaseDecision]:
        """The trace of the last REAL answer graded through the pipeline (never a preview)."""
        return self._last_decision

    # --- computation ----------------------------------------------------------------
    def compute_ease(
        self,
        card: Any,
        requested: int,
        *,
        apply: bool = True,
        ease_max: int = EASE_MAX,
    ) -> int:
        """Return the ease ``card`` should be graded at, folding all transformers.

        Pass ``apply=False`` for a non-destructive PREVIEW (transformers peek instead of
        consume — used by display_interval's label); ``ease_max`` clamps to the card's real
        answer-button count when the caller knows it.
        """
        return self.decide(card, requested, apply=apply, ease_max=ease_max).final

    def decide(
        self,
        card: Any,
        requested: int,
        *,
        apply: bool = True,
        ease_max: Optional[int] = None,
    ) -> EaseDecision:
        """Like :meth:`compute_ease`, but return the whole trace (who changed the ease).

        ``ease_max`` defaults to ``card``'s real answer-button count (3 while (re)learning),
        so a caller never has to know how to ask the scheduler for it.
        """
        if ease_max is None:
            ease_max = anki_compat.answer_button_count(card)
        return trace_ease(
            card,
            requested,
            sorted(self._entries.values()),
            apply=apply,
            ease_max=ease_max,
        )

    # --- Anki glue ------------------------------------------------------------------
    def install(self) -> None:
        """Wrap ``Reviewer._answerCard`` exactly once. Idempotent."""
        if self._installed:
            return
        from aqt.reviewer import Reviewer

        orig = Reviewer._answerCard
        self._orig = orig
        pipeline = self

        # Name mirrors Anki's Reviewer._answerCard for clarity at the patch site.
        def _answerCard(reviewer: Any, ease: int) -> Any:  # noqa: N802
            card = getattr(reviewer, "card", None)
            # Anki grades nothing unless the answer side is showing, yet an answer key pressed
            # on the question side still lands here. Folding then would CONSUME what a
            # transformer staged (a template reports its score before its card flips) for a
            # call that grades nothing, so the answer that follows would go unmeasured.
            # The same gate keeps such a press out of the record: it is no answer, and must
            # not replace the last real one.
            answering = getattr(reviewer, "state", None) == "answer"
            if card is not None and answering:
                # Resilience: a buggy transformer must NOT break grading — log and fall back
                # to the user's requested ease, then always call the original answer flow.
                # decide() clamps to the card's real answer-button count (3 while learning).
                # No "any transformers?" shortcut: with none, the answer is still recorded,
                # so a last decision never outlives the transformers that made it.
                try:
                    decision = pipeline.decide(card, ease)
                    ease = decision.final
                    # Recorded BEFORE the original runs: it shows the next card, whose
                    # question-side display reports this decision.
                    pipeline._last_decision = decision
                except Exception:
                    from omnia.core.components.logs import get_logger

                    get_logger().exception("ease pipeline: compute_ease failed")
            return orig(reviewer, ease)

        Reviewer._answerCard = _answerCard  # type: ignore[method-assign]
        anki_compat.subscribe_hook("reviewer_will_end", self._forget_last_decision)
        self._installed = True

    def uninstall(self) -> None:
        """Restore the original ``_answerCard`` (used on add-on teardown)."""
        if not self._installed or self._orig is None:
            return
        from aqt.reviewer import Reviewer

        Reviewer._answerCard = self._orig  # type: ignore[method-assign]
        anki_compat.unsubscribe_hook("reviewer_will_end", self._forget_last_decision)
        self._installed = False
        self._orig = None

    def _forget_last_decision(self, *_args: Any) -> None:
        """Leaving the reviewer: the next session's first card has no "last card" to report."""
        self._last_decision = None
