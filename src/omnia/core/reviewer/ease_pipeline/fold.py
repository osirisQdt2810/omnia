"""The fold: a requested ease through the ordered transformers, traced step by step.

Pure: no ``aqt``/``anki`` import. :class:`~.seam.EasePipeline` is the Anki glue that calls it.
"""

from __future__ import annotations

import inspect
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Optional

# An ease transformer: ``(card, ease) -> int | None`` (return None to pass the current ease
# through unchanged). A transformer may optionally declare an ``apply`` keyword to distinguish
# the real grade (``apply=True``) from a non-destructive preview (``apply=False``, used by
# display_interval's label); the pipeline threads ``apply`` only to transformers that declare
# it, so a preview never consumes a transformer's staged state.
EaseTransformer = Callable[..., Optional[int]]

EASE_MIN = 1
EASE_MAX = 4
#: Anki's answer-button names by ease, for anything that tells the learner about a grade.
EASE_NAMES = {1: "Again", 2: "Hard", 3: "Good", 4: "Easy"}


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
