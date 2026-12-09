"""The reviewer ease pipeline (ADR-003).

``Reviewer._answerCard`` is wrapped **exactly once**. Features that change the graded ease
register an ordered *ease transformer* ``(card, ease) -> ease | None`` (return None to leave
the ease unchanged). When a card is answered, the requested ease is folded through every
registered transformer in ascending ``priority`` order, so features compose deterministically
instead of fighting over the monkeypatch.

Transformers come in two kinds. Some *measure* the recall — typed_accuracy reads the grade
off how much of the typed answer was right — and return a :class:`MeasuredEase` carrying that
score. Others apply a rule of thumb — overdue_guard lowers a late card because lateness suggests
a weaker memory — and weigh the measured score they are handed against their own trust mark:
evidence of recall beats a guess from the calendar. FSRS learns from the grades it is given, so
a rule overriding a measurement teaches it something false. That is also the grading order:
the measuring graders run first (lower priority), the rules of thumb after them.

The pipeline also EXPLAINS itself, because a learner running several graders cannot tell
which of them changed a card's grade. A feature may register a *describer*
``(card) -> GraderStatus | None`` saying what it will do to the card on screen;
:meth:`EasePipeline.describe_all` lists them in priority order, and every fold is traced
(:func:`trace_ease`) into an :class:`EaseDecision` naming the transformers that spoke, so the
last real answer can be reported as "graded Hard by Overdue Guard". A feature whose description
changes after the card is drawn (a grade measured late) calls
:meth:`EasePipeline.announce_status_change`; whoever displays the descriptions listens. The
pipeline never learns who describes or who listens.

A measuring grader may also let other features ADJUST its score before it maps the score to a
band (ADR-092): a *score adjuster* ``(card, score) -> score | None`` is registered with
:meth:`EasePipeline.add_score_adjuster`, and the grader folds every one through
:meth:`EasePipeline.adjust_score`. Memory Stages lowers a score answered with a hint this way;
the graders never learn who adjusts, or why.

The folding logic (:func:`trace_ease` / :func:`fold_ease`) is pure and unit-tested; the
:class:`EasePipeline` class is the thin Anki glue that owns the single patch.
"""

from __future__ import annotations

import inspect
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Optional

from omnia.core.system import anki_compat

# An ease transformer: ``(card, ease) -> int | None`` (return None to pass the current ease
# through unchanged). A transformer may optionally declare an ``apply`` keyword to distinguish
# the real grade (``apply=True``) from a non-destructive preview (``apply=False``, used by
# display_interval's label); the pipeline threads ``apply`` only to transformers that declare
# it, so a preview never consumes a transformer's staged state.
EaseTransformer = Callable[..., Optional[int]]

# A score adjuster: ``(card, score 0..1) -> new score | None`` (None: leave it unchanged).
ScoreAdjuster = Callable[[Any, float], Optional[float]]

EASE_MIN = 1
EASE_MAX = 4
#: Anki's answer-button names by ease, for anything that tells the learner about a grade.
EASE_NAMES = {1: "Again", 2: "Hard", 3: "Good", 4: "Easy"}


@dataclass(frozen=True)
class GraderStatus:
    """What one grading feature says about the card on screen, for the learner to read.

    Attributes:
        plugin_id: The describing feature.
        name: Its display name, e.g. ``"Overdue Guard"``.
        label: A one-word token for a compact summary, e.g. ``"Overdue"``.
        state: Short state, e.g. ``"on"``, ``"measured: Good"``, ``"overdue → Hard"``.
        reason: One line saying why, e.g. ``"12 days late on a 10-day interval"``.
        applies: False when the feature is on but will not touch this card (no typing box,
            not overdue, paused); a display lists it dimmed and leaves it out of a summary.
        presses: The ease this feature presses on the learner's behalf (Auto Flip's timed
            Good), or None for a feature that only rewrites a press. It is the "requested" ease
            of the fold rather than a step of it, so the pipeline could not otherwise say who
            chose it.
        intervals: The interval, in seconds, the card will really wait when it is FINALLY
            graded at an ease, for the eases where this feature changes Anki's schedule after
            the answer, as ``(ease, seconds)`` pairs (Overdue Guard's cap on a late Hard:
            ``((2, 12 * 86_400),)``). Empty when it changes none; a display shows Anki's own
            interval for every other ease. Pairs rather than a dict keep the status frozen and
            hashable; read them by ease with :meth:`intervals_by_ease`.
    """

    plugin_id: str
    name: str
    label: str
    state: str
    reason: str = ""
    applies: bool = True
    presses: Optional[int] = None
    intervals: tuple[tuple[int, int], ...] = ()

    def intervals_by_ease(self) -> dict[int, int]:
        """:attr:`intervals` keyed by ease, in a fresh dict the caller may change."""
        return dict(self.intervals)


# A describer: ``(card) -> GraderStatus | None`` (None: nothing to say about this card).
GraderDescriber = Callable[[Any], Optional[GraderStatus]]


@dataclass(frozen=True)
class EaseStep:
    """One transformer that returned an ease during a fold (None results are not steps)."""

    plugin_id: str
    before: int
    after: int
    measured: bool
    #: The measured score (0..1) of a measured step (:attr:`MeasuredEase.score`), else None.
    score: Optional[float] = None


@dataclass(frozen=True)
class EaseDecision:
    """The trace of one fold: what was asked, what came out, and who spoke on the way.

    Attributes:
        card_id: The card's id (``None`` when the card carries none).
        requested: The ease asked for — a button press, or a feature pressing one.
        final: The ease the card is (or, for a preview, would be) graded at.
        steps: Every transformer that returned an ease, in fold order.
    """

    card_id: Any
    requested: int
    final: int
    steps: tuple[EaseStep, ...] = ()

    @property
    def decided_by(self) -> Optional[EaseStep]:
        """The transformer whose ease stood, or None when nobody changed the request.

        The last step that CHANGED the ease, or that measured it (a measured Good on a Good
        press is still the reason the card got Good). A rule returning the ease it was handed
        decided nothing: a Hard pressed on an overdue card is the learner's Hard, not
        "Hard by Overdue Guard".
        """
        for step in reversed(self.steps):
            if step.measured or step.after != step.before:
                return step
        return None


class MeasuredEase(int):
    """An ease read off evidence of this answer's recall, rather than decided by a rule.

    Returned by a transformer instead of a plain ``int`` to mark it as such. It IS an ``int``,
    so a caller that does not care sees the ease unchanged (arithmetic on it gives a plain
    ``int``); :func:`fold_ease` hands it to the later transformers as the running ease.

    Attributes:
        score: How much of the answer was right, 0..1, as the grader measured it (typed
            accuracy, key-phrase coverage, a quiz's share right). A rule of thumb reads it to
            decide whether the measurement is strong enough to stand against its guess
            (Overdue Guard's trust mark). Clamped to 0..1.
    """

    score: float

    def __new__(cls, ease: int, score: float) -> MeasuredEase:
        """The ease ``ease``, measured at ``score`` (0..1)."""
        measured = super().__new__(cls, ease)
        measured.score = max(0.0, min(1.0, float(score)))
        return measured

    def __getnewargs__(self) -> tuple[int, float]:  # type: ignore[override]
        # A copy or pickle rebuilds it through __new__, which needs the score too.
        return (int(self), self.score)

    def __repr__(self) -> str:
        return f"MeasuredEase({int(self)}, score={self.score:g})"

    def __str__(self) -> str:
        # ``int`` prints through ``repr``; an ease formatted into a log line or a message
        # must still read "3".
        return int.__repr__(self)


def _accepts_apply(fn: EaseTransformer) -> bool:
    """Return True if ``fn`` declares an ``apply`` parameter (opts into preview semantics)."""
    try:
        return "apply" in inspect.signature(fn).parameters
    except (TypeError, ValueError):
        return False


@dataclass(order=True)
class _Entry:
    priority: int
    plugin_id: str
    # Sorting compares (priority, plugin_id) only; never the callable (functions aren't
    # orderable, and plugin_id is unique anyway — this just makes the tie-break explicit).
    fn: EaseTransformer = field(compare=False)
    # True when ``fn`` declares an ``apply`` keyword and so opts into preview semantics (peek
    # instead of consume when apply=False). Detected once at registration, not per fold.
    wants_apply: bool = field(default=False, compare=False)


def fold_ease(
    card: Any,
    requested: int,
    entries: list[_Entry],
    *,
    apply: bool = True,
    ease_max: int = EASE_MAX,
) -> int:
    """Fold ``requested`` through ``entries`` and return the ease (see :func:`trace_ease`)."""
    return trace_ease(card, requested, entries, apply=apply, ease_max=ease_max).final


def trace_ease(
    card: Any,
    requested: int,
    entries: list[_Entry],
    *,
    apply: bool = True,
    ease_max: int = EASE_MAX,
) -> EaseDecision:
    """Fold ``requested`` through ``entries`` (already priority-sorted), recording each step.

    A transformer returning None leaves the running ease unchanged. Results are clamped to
    the valid ``1..ease_max`` range so a misbehaving transformer can't produce an invalid ease
    (``ease_max`` reflects the card's actual answer-button count when the caller knows it — a
    learning/relearning card shows only 3 buttons).

    ``apply`` distinguishes the real grade (``True``) from a non-destructive preview
    (``False``); it is threaded only to transformers that declare an ``apply`` parameter, so a
    preview never consumes a transformer's staged state.

    Once a transformer returns a :class:`MeasuredEase`, the running ease handed to the next
    transformer stays one (with its score) until a transformer replaces it with a plain ``int``.
    A transformer handing back the very :class:`MeasuredEase` it received measured nothing
    itself: its step is not ``measured``, so :attr:`EaseDecision.decided_by` does not credit
    it with the grade.
    """
    ease = requested
    steps: list[EaseStep] = []
    for entry in entries:
        if entry.wants_apply:
            result = entry.fn(card, ease, apply=apply)
        else:
            result = entry.fn(card, ease)
        if result is not None:
            before = int(ease)
            clamped = max(EASE_MIN, min(ease_max, int(result)))
            score = result.score if isinstance(result, MeasuredEase) else None
            fresh = score is not None and result is not ease
            ease = clamped if score is None else MeasuredEase(clamped, score)
            steps.append(
                EaseStep(
                    entry.plugin_id, before, clamped, fresh, score if fresh else None
                )
            )
    return EaseDecision(getattr(card, "id", None), requested, int(ease), tuple(steps))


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


@dataclass(frozen=True)
class GraderSlot:
    """One grading feature's place in the pipeline, card-independent (ADR-023/028/033).

    What :meth:`EasePipeline.grader_order` reports, so something outside the reviewer (the
    Assistant's facts sheet) can say which graders run and in what order without holding a
    card or a callable.

    Attributes:
        plugin_id: The registering feature.
        priority: Where it runs; lower runs earlier.
        transforms: True when it rewrites the grade (a transformer); False for a feature that
            only describes what it does (Auto Flip presses a button instead).
    """

    plugin_id: str
    priority: int
    transforms: bool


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
