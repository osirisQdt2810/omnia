"""The fold: a requested ease through the ordered graders and rules, traced step by step.

The rule (ADR-094, amended by ADR-104), over the entries in their effective priority order,
top to bottom like a pipeline:

* a **grader** measures the answer and returns a :class:`MeasuredEase` (or None: it measured
  nothing, and the grade so far passes on untouched). Every grader is called, and one that
  measured REPLACES the grade so far: the last measuring grader in the order wins;
* a **rule** of thumb (Overdue Guard) is always called, at its own position, and folds over the
  running ease: the press, or the grade measured before it;
* an entry that raises is logged and skipped: the grade falls back to the next one, or the
  press.

Pure: no ``aqt``/``anki`` import. :class:`~.seam.EasePipeline` is the Anki glue that calls it.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Any, Optional

from omnia.core.language.i18n import tr
from omnia.core.reviewer.ease_pipeline.sources import GradeSource

# An ease transformer: ``(card, ease, *, apply) -> MeasuredEase | int | None`` (None: pass the
# running ease on unchanged). ``apply`` tells the real grade (True) from a non-destructive
# preview (False, display_interval's label): a preview must never consume staged state.
EaseTransformer = Callable[..., Optional[int]]

EASE_MIN = 1
EASE_MAX = 4
#: Anki's answer-button names by ease, for anything that tells the learner about a grade.
EASE_NAMES = {1: "Again", 2: "Hard", 3: "Good", 4: "Easy"}


@dataclass(frozen=True)
class EaseStep:
    """One entry that returned an ease during a fold (None results are not steps).

    Attributes:
        plugin_id: The entry's feature.
        before: The running ease it was handed.
        after: The ease it returned, clamped.
        measured: It measured the answer (a fresh :class:`MeasuredEase`).
        score: The measured score (0..1) of a measured step, else None.
        source: What a measured step was read off, else None.
        raw: The score before its deductions (a measured step), else None.
        deductions: ``(label, 0..1)`` the score paid, in order (help, self-correction…).
        raw_label: What the score before its deductions is called (``"correct"``), or None.
    """

    plugin_id: str
    before: int
    after: int
    measured: bool
    score: Optional[float] = None
    source: Optional[GradeSource] = None
    raw: Optional[float] = None
    deductions: tuple[tuple[Any, float], ...] = ()
    raw_label: Any = None

    def words(self) -> str:
        """What the step did, for Grading Status, in the interface language.

        A measured step shows its score and what it paid: ``"75% → Hard"``, or
        ``"100% − self-correction 25% = 75% → Hard"`` (``"correct 100% − …"`` when the grader
        names its raw score); a rule, the change it made
        (``"Good → Hard"``); ``""`` for a step that changed nothing and measured nothing.
        """
        after = EASE_NAMES.get(self.after, str(self.after))
        if self.score is None:
            if self.after == self.before:
                return ""
            return f"{EASE_NAMES.get(self.before, str(self.before))} → {after}"
        paid = "".join(
            f" − {tr(label)} {_percent(value)}" for label, value in self.deductions
        )
        named = f"{tr(self.raw_label)} " if self.raw_label is not None else ""
        if not paid:
            return f"{named}{_percent(self.score)} → {after}"
        raw = self.score if self.raw is None else self.raw
        return f"{named}{_percent(raw)}{paid} = {_percent(self.score)} → {after}"


def _percent(value: float) -> str:
    """``0.755`` -> ``"75.5%"``: one decimal at most, none when whole."""
    return f"{round(value * 100, 1):g}%"


@dataclass(frozen=True)
class EaseDecision:
    """The trace of one fold: what was asked, what came out, and who spoke on the way.

    Attributes:
        card_id: The card's id (``None`` when the card carries none).
        requested: The ease asked for — a button press, or a feature pressing one.
        final: The ease the card is (or, for a preview, would be) graded at.
        steps: Every entry that returned an ease, in fold order.
        penalty: The help penalty declared for the card when it was folded (0..1).
    """

    card_id: Any
    requested: int
    final: int
    steps: tuple[EaseStep, ...] = ()
    penalty: float = 0.0

    @property
    def decided_by(self) -> Optional[EaseStep]:
        """The entry whose ease stood, or None when nobody changed the request.

        The last step that CHANGED the ease, or that measured it (a measured Good on a Good
        press is still the reason the card got Good). A rule returning the ease it was handed
        decided nothing: a Hard pressed on an overdue card is the learner's Hard, not
        "Hard by Overdue Guard".
        """
        for step in reversed(self.steps):
            if step.measured or step.after != step.before:
                return step
        return None

    @property
    def graded(self) -> Optional[EaseStep]:
        """The measurement that stood: the LAST step that measured the answer, if one did.

        A grader lower in the order replaces what an earlier one measured (ADR-104).
        """
        return next((step for step in reversed(self.steps) if step.measured), None)

    def replaced_by(self, step: EaseStep) -> Optional[EaseStep]:
        """The later measured step that replaced ``step``'s measurement, or None.

        None for a step that measured nothing (a rule), or whose measurement stood.
        """
        if not step.measured or step not in self.steps:
            return None
        later = self.steps[self.steps.index(step) + 1 :]
        return next((other for other in later if other.measured), None)

    @property
    def source(self) -> GradeSource:
        """What the grade was read off: the measuring step's source, else the press."""
        graded = self.graded
        if graded is None or graded.source is None:
            return GradeSource.BUTTON
        return graded.source


class MeasuredEase(int):
    """An ease read off evidence of this answer's recall, rather than decided by a rule.

    Returned by a grader instead of a plain ``int`` to mark it as such. It IS an ``int``, so a
    caller that does not care sees the ease unchanged (arithmetic on it gives a plain ``int``);
    :func:`trace_ease` hands it to the later rules as the running ease.

    Attributes:
        score: How much of the answer was right, 0..1, as the grader measured it (typed
            accuracy, key-phrase coverage, a quiz's share right). Clamped to 0..1.
        source: What it was read off; a rule of thumb (Overdue Guard) trusts by source.
        raw: The score before its deductions (:attr:`score` when it paid none).
        deductions: ``(label, 0..1)``: what the score paid, each as ``score × (1 − p)``, in
            the interface language's words (a ``Text``): the help it was given, a
            self-correction, a slow answer. Grading Status shows them.
        raw_label: What :attr:`raw` is called where it is shown (a ``Text``, ``"correct"``),
            or None.
    """

    score: float
    source: GradeSource
    raw: float
    deductions: tuple[tuple[Any, float], ...]
    raw_label: Any

    def __new__(
        cls,
        ease: int,
        score: float,
        source: GradeSource,
        raw: Optional[float] = None,
        deductions: tuple[tuple[Any, float], ...] = (),
        raw_label: Any = None,
    ) -> MeasuredEase:
        """The ease ``ease``, measured at ``score`` (0..1) off ``source``."""
        measured = super().__new__(cls, ease)
        measured.score = max(0.0, min(1.0, float(score)))
        measured.source = GradeSource(source)
        measured.raw = measured.score if raw is None else max(0.0, min(1.0, float(raw)))
        measured.deductions = tuple(deductions)
        measured.raw_label = raw_label
        return measured

    def __getnewargs__(  # type: ignore[override]
        self,
    ) -> tuple[int, float, GradeSource, float, tuple[tuple[Any, float], ...], Any]:
        # A copy or pickle rebuilds it through __new__, which needs every part too.
        return (
            int(self),
            self.score,
            self.source,
            self.raw,
            self.deductions,
            self.raw_label,
        )

    def __repr__(self) -> str:
        return (
            f"MeasuredEase({int(self)}, score={self.score:g}, "
            f"source={self.source.value})"
        )

    def __str__(self) -> str:
        # ``int`` prints through ``repr``; an ease formatted into a log line or a message
        # must still read "3".
        return int.__repr__(self)


@dataclass(order=True)
class _Entry:
    """One registered transformer, at its effective priority for the card being folded."""

    priority: int
    plugin_id: str
    # Sorting compares (priority, plugin_id) only; never the callable (functions aren't
    # orderable, and plugin_id is unique anyway — this just makes the tie-break explicit).
    fn: EaseTransformer = field(compare=False)
    #: A rule of thumb, folding over the running ease. False: a grader, whose measurement
    #: replaces the grade so far. Both are always called.
    rule: bool = field(default=False, compare=False)


def fold_ease(
    card: Any,
    requested: int,
    entries: Sequence[_Entry],
    *,
    apply: bool = True,
    ease_max: int = EASE_MAX,
) -> int:
    """Fold ``requested`` through ``entries`` and return the ease (see :func:`trace_ease`)."""
    return trace_ease(card, requested, entries, apply=apply, ease_max=ease_max).final


def trace_ease(
    card: Any,
    requested: int,
    entries: Sequence[_Entry],
    *,
    apply: bool = True,
    ease_max: int = EASE_MAX,
) -> EaseDecision:
    """Fold ``requested`` through ``entries`` (already in order), recording each step.

    See the module docstring for the rule. Results are clamped to ``1..ease_max`` so a
    misbehaving entry can't produce an invalid ease (``ease_max`` is the card's real
    answer-button count when the caller knows it — a learning card shows only 3 buttons).
    ``apply`` is handed to every entry: a preview (False) must not consume staged state.

    A rule handing back the very :class:`MeasuredEase` it received measured nothing itself: its
    step is not ``measured``, so :attr:`EaseDecision.decided_by` does not credit it.
    """
    ease = requested
    steps: list[EaseStep] = []
    for entry in entries:
        try:
            result = entry.fn(card, ease, apply=apply)
        except Exception:
            from omnia.core.components.logs import get_logger

            get_logger().exception("ease pipeline: %s failed", entry.plugin_id)
            continue
        if result is None:
            continue
        before = int(ease)
        clamped = max(EASE_MIN, min(ease_max, int(result)))
        reading = result if isinstance(result, MeasuredEase) else None
        fresh = reading is not None and reading is not ease
        if reading is not None:
            ease = MeasuredEase(clamped, reading.score, reading.source)
        else:
            ease = clamped
        steps.append(
            EaseStep(
                entry.plugin_id,
                before,
                clamped,
                fresh,
                reading.score if fresh and reading is not None else None,
                reading.source if fresh and reading is not None else None,
                # The score before deductions, only when it paid some.
                (
                    reading.raw
                    if fresh and reading is not None and reading.deductions
                    else None
                ),
                reading.deductions if fresh and reading is not None else (),
                reading.raw_label if fresh and reading is not None else None,
            )
        )
    return EaseDecision(getattr(card, "id", None), requested, int(ease), tuple(steps))
