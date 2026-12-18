"""The Anki glue of the ease pipeline: :class:`EasePipeline`, which owns the one wrap.

It keeps the registered graders, rules and describers, the learner's order over them, the
adjustments declared for the card on screen and the status listeners; folds a card's requested
ease through :func:`~.fold.trace_ease`; and patches ``Reviewer._answerCard`` exactly once
(ADR-003).
"""

from __future__ import annotations

import dataclasses
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any, Optional

from omnia.core.reviewer.ease_pipeline.adjustments import (
    AdjustedScore,
    Adjustment,
    AdjustmentCombiner,
    AdjustmentDeclarations,
)
from omnia.core.reviewer.ease_pipeline.fold import (
    EASE_MAX,
    EaseDecision,
    EaseTransformer,
    trace_ease,
)
from omnia.core.reviewer.ease_pipeline.fold.folder import _Entry
from omnia.core.reviewer.ease_pipeline.showing import Showing
from omnia.core.reviewer.ease_pipeline.sources import GradeSource
from omnia.core.reviewer.ease_pipeline.status import (
    GraderDescriber,
    GraderSlot,
    GraderStatus,
)
from omnia.core.system import anki_compat


@dataclass(frozen=True)
class _Registration:
    """What one feature registered: a transformer, a describer, or both."""

    plugin_id: str
    priority: int
    fn: Optional[EaseTransformer] = None
    rule: bool = False
    measures: frozenset[GradeSource] = frozenset()
    describer: Optional[GraderDescriber] = None


def _orders(values: Mapping[Any, Any]) -> dict[str, int]:
    """``{plugin id: priority}`` with the entries that are not whole numbers left out."""
    return {
        str(key): value
        for key, value in values.items()
        if isinstance(value, int) and not isinstance(value, bool)
    }


def _template_name(card: Any) -> str:
    """The name of ``card``'s template, or ``""`` when it cannot be read (no note, a stub)."""
    try:
        return anki_compat.card_template_name(card)
    except (AttributeError, KeyError, TypeError):
        return ""


class EasePipeline:
    """Owns the single ``Reviewer._answerCard`` wrap and what the grade is folded through."""

    def __init__(self) -> None:
        self._registered: dict[str, _Registration] = {}
        self._order: dict[str, int] = {}
        self._order_by_note_type: dict[str, dict[str, int]] = {}
        self._order_by_template: dict[str, dict[str, dict[str, int]]] = {}
        self._declarations = AdjustmentDeclarations()
        self._combiner = AdjustmentCombiner()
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
        *,
        rule: bool = False,
        measures: frozenset[GradeSource] = frozenset(),
        describer: Optional[GraderDescriber] = None,
    ) -> None:
        """Register (or replace) ``plugin_id``'s grader or rule, at ``priority``.

        Args:
            plugin_id: The owning feature; one transformer per feature.
            fn: ``(card, ease, *, apply) -> MeasuredEase | int | None``.
            priority: Where it runs unless the learner moved it; lower runs earlier.
            rule: A rule of thumb, folded over the running ease whatever measured it. False:
                a grader, whose measurement replaces the grade so far (see ``fold``).
            measures: What a grader can measure, for whoever says what grades a card.
            describer: What it says about the card on screen, listed at its place.
        """
        self._registered[plugin_id] = _Registration(
            plugin_id, priority, fn, rule, frozenset(measures), describer
        )

    def remove_transformer(self, plugin_id: str) -> None:
        """Remove ``plugin_id``'s transformer and its describer (safe if absent)."""
        self._registered.pop(plugin_id, None)

    def has_transformers(self) -> bool:
        """Return True if any grader or rule is currently registered."""
        return any(reg.fn is not None for reg in self._registered.values())

    # --- the learner's order ------------------------------------------------------------
    def set_order_overrides(
        self,
        default: Mapping[str, int],
        by_note_type: Mapping[str, Mapping[str, int]] | None = None,
        by_template: Mapping[str, Mapping[str, Mapping[str, int]]] | None = None,
    ) -> None:
        """Replace the learner's order: ``{plugin id: priority}``, per note type and template.

        A feature's priority on a card is its card template's entry, else its note type's,
        else ``default``'s, else the one it registered. An id with no feature registered is
        kept, so a feature switched on later takes its place; an entry that is not a whole
        number is ignored.

        Args:
            default: The order every note type reads.
            by_note_type: ``{note type id (str): {plugin id: priority}}``.
            by_template: ``{note type id (str): {template name: {plugin id: priority}}}``.
        """
        self._order = _orders(default)
        self._order_by_note_type = {
            str(note_type): _orders(values)
            for note_type, values in (by_note_type or {}).items()
            if isinstance(values, Mapping)
        }
        self._order_by_template = {
            str(note_type): {
                str(name): _orders(values)
                for name, values in templates.items()
                if isinstance(values, Mapping)
            }
            for note_type, templates in (by_template or {}).items()
            if isinstance(templates, Mapping)
        }

    def order_overrides(self) -> dict[str, int]:
        """The learner's order every note type reads (a copy)."""
        return dict(self._order)

    def grader_order(self, card: Any = None) -> tuple[GraderSlot, ...]:
        """Every registered feature in the order the grade is decided; read-only.

        On ``card``'s card template and note type when one is given (their own orders, if they
        have one), else the order every note type reads. Ties break on the plugin id, as the fold itself does.
        Only features registered now appear, so a switched-off grader is absent.
        """
        overrides = self._overrides_for(card)
        return tuple(
            GraderSlot(
                reg.plugin_id,
                overrides.get(reg.plugin_id, reg.priority),
                reg.priority,
                reg.fn is not None,
                reg.rule,
                reg.measures,
            )
            for reg in self._ordered(overrides)
        )

    def _overrides_for(self, card: Any) -> dict[str, int]:
        """The order ``card`` is folded in: its template's over its note type's over the default."""
        if card is None or not (self._order_by_note_type or self._order_by_template):
            return self._order
        note_type = anki_compat.card_note_type_id(card)
        if not note_type:
            return self._order
        merged = {**self._order, **self._order_by_note_type.get(str(note_type), {})}
        templates = self._order_by_template.get(str(note_type))
        if templates:
            merged.update(templates.get(_template_name(card), {}))
        return merged

    def _ordered(self, overrides: Mapping[str, int]) -> list[_Registration]:
        return sorted(
            self._registered.values(),
            key=lambda reg: (overrides.get(reg.plugin_id, reg.priority), reg.plugin_id),
        )

    # --- adjustments (declared by a feature, applied to each grader's own score) ------
    def declare(self, owner: str, card: Any, adjustment: Adjustment) -> None:
        """``owner`` adjusts the answer to ``card``'s showing by ``adjustment``.

        Adds to ``owner``'s other adjustments for the same showing; see :mod:`.adjustments`.
        """
        self._declarations.declare(owner, Showing.of(card), adjustment)

    def withdraw(self, owner: str) -> None:
        """Forget every adjustment ``owner`` declared (safe if it declared none)."""
        self._declarations.withdraw(owner)

    def adjust(self, card: Any, source: GradeSource, score: float) -> AdjustedScore:
        """``score``, measured off ``source`` for ``card``, with the showing's adjustments.

        Only the adjustments declared for ``card``'s showing that apply to ``source`` count:
        ``s'' = R + (1 − R)(1 − P)·s``. With none, the score comes back unchanged. A grader
        grades the result's ``final`` by its own bands and carries the result in its
        :class:`~.fold.MeasuredEase`, so the trace shows every step.
        """
        declared = self._declarations.for_showing(Showing.of(card), source)
        return self._combiner.adjust(score, declared)

    # --- description (what each feature will do to the card on screen) --------------
    def add_describer(
        self, plugin_id: str, fn: GraderDescriber, priority: int = 0
    ) -> None:
        """Register (or replace) the describer of a feature that grades nothing.

        A feature that presses a button rather than rewriting one (Auto Flip) has no
        transformer, and is listed at ``priority``. A grader or rule passes its describer to
        :meth:`add_transformer` instead, so it is listed where it runs.
        """
        current = self._registered.get(plugin_id)
        if current is not None and current.fn is not None:
            self._registered[plugin_id] = dataclasses.replace(current, describer=fn)
            return
        self._registered[plugin_id] = _Registration(plugin_id, priority, describer=fn)

    def remove_describer(self, plugin_id: str) -> None:
        """Remove ``plugin_id``'s describer (safe if absent); its transformer stays."""
        current = self._registered.get(plugin_id)
        if current is None:
            return
        if current.fn is None:
            del self._registered[plugin_id]
        else:
            self._registered[plugin_id] = dataclasses.replace(current, describer=None)

    def describe_all(self, card: Any) -> list[GraderStatus]:
        """Every describer's status for ``card``, in the order its grade is decided.

        A describer returning None is left out; one that raises is logged and left out, so a
        bug in one feature's explanation cannot hide every other's.
        """
        statuses: list[GraderStatus] = []
        for reg in self._ordered(self._overrides_for(card)):
            if reg.describer is None:
                continue
            try:
                status = reg.describer(card)
            except Exception:
                from omnia.core.components.logs import get_logger

                get_logger().exception(
                    "ease pipeline: %s describer failed", reg.plugin_id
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
        a choice clicked) or whose runtime state flips (Auto Flip's Ctrl+J). Each listener
        runs isolated: the caller is usually a ``pycmd`` handler that grades a card.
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
        """Return the ease ``card`` should be graded at (see :meth:`decide`).

        ``ease_max`` clamps to the card's real answer-button count when the caller knows it.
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
        """Fold ``requested`` for ``card`` and return the whole trace (who changed the ease).

        Pass ``apply=False`` for a non-destructive PREVIEW (graders peek instead of consume —
        display_interval's label). ``ease_max`` defaults to ``card``'s real answer-button
        count (3 while (re)learning).
        """
        if ease_max is None:
            ease_max = anki_compat.answer_button_count(card)
        overrides = self._overrides_for(card)
        entries = [
            _Entry(
                overrides.get(reg.plugin_id, reg.priority), reg.plugin_id, fn, reg.rule
            )
            for reg in self._ordered(overrides)
            if (fn := reg.fn) is not None
        ]
        return trace_ease(card, requested, entries, apply=apply, ease_max=ease_max)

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
            # grader staged (a choice is clicked before its card flips) for a call that grades
            # nothing, so the answer that follows would go unmeasured. The same gate keeps
            # such a press out of the record: it is no answer, and must not replace the last.
            answering = getattr(reviewer, "state", None) == "answer"
            if card is not None and answering:
                # Resilience: a buggy transformer must NOT break grading — log and fall back
                # to the user's requested ease, then always call the original answer flow.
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
        anki_compat.subscribe_hook("reviewer_did_show_question", self._on_question)
        anki_compat.subscribe_hook("reviewer_will_end", self._on_review_end)
        self._installed = True

    def uninstall(self) -> None:
        """Restore the original ``_answerCard`` (used on add-on teardown)."""
        if not self._installed or self._orig is None:
            return
        from aqt.reviewer import Reviewer

        Reviewer._answerCard = self._orig  # type: ignore[method-assign]
        anki_compat.unsubscribe_hook("reviewer_did_show_question", self._on_question)
        anki_compat.unsubscribe_hook("reviewer_will_end", self._on_review_end)
        self._installed = False
        self._orig = None

    def _on_question(self, card: Any) -> None:
        """A question is shown: only its own showing's adjustments are kept."""
        self._declarations.keep_only(Showing.of(card))

    def _on_review_end(self, *_args: Any) -> None:
        """Leaving the reviewer: no "last card" to report, no adjustment on any card."""
        self._last_decision = None
        self._declarations.clear()
