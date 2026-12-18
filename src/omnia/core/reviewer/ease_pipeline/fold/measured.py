"""An ease a grader measured: :class:`MeasuredEase`, and the eases' range and names.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from typing import Any, Optional

from omnia.core.reviewer.ease_pipeline.adjustments import AdjustedScore
from omnia.core.reviewer.ease_pipeline.sources import GradeSource

EASE_MIN = 1
EASE_MAX = 4
#: Anki's answer-button names by ease, for anything that tells the learner about a grade.
EASE_NAMES = {1: "Again", 2: "Hard", 3: "Good", 4: "Easy"}


class MeasuredEase(int):
    """An ease read off evidence of this answer's recall, rather than decided by a rule.

    Returned by a grader instead of a plain ``int`` to mark it as such. It IS an ``int``, so a
    caller that does not care sees the ease unchanged (arithmetic on it gives a plain ``int``);
    :func:`~.folder.trace_ease` hands it to the later rules as the running ease.

    Attributes:
        score: The score the ease was read off, 0..1: what the grader measured (typed
            accuracy, key-phrase coverage, a quiz's share right), after the adjustments
            declared for the showing (:attr:`adjusted`). Clamped to 0..1.
        source: What it was read off; a rule of thumb (Overdue Guard) trusts by source.
        raw: The score before the grader's own deductions (:attr:`score` when it paid none).
        deductions: ``(label, 0..1)``: what the grader's own measurement paid, each as
            ``score × (1 − p)``, in the interface language's words (a ``Text``): a
            self-correction, a slow answer. Grading Status shows them.
        raw_label: What :attr:`raw` is called where it is shown (a ``Text``, ``"correct"``),
            or None.
        adjusted: The penalties and rewards declared for the showing, applied to the grader's
            own score (:meth:`EasePipeline.adjust`), or None when the grader asked for none.
    """

    score: float
    source: GradeSource
    raw: float
    deductions: tuple[tuple[Any, float], ...]
    raw_label: Any
    adjusted: Optional[AdjustedScore]

    def __new__(
        cls,
        ease: int,
        score: float,
        source: GradeSource,
        raw: Optional[float] = None,
        deductions: tuple[tuple[Any, float], ...] = (),
        raw_label: Any = None,
        adjusted: Optional[AdjustedScore] = None,
    ) -> MeasuredEase:
        """The ease ``ease``, measured at ``score`` (0..1) off ``source``."""
        measured = super().__new__(cls, ease)
        measured.score = max(0.0, min(1.0, float(score)))
        measured.source = GradeSource(source)
        measured.raw = measured.score if raw is None else max(0.0, min(1.0, float(raw)))
        measured.deductions = tuple(deductions)
        measured.raw_label = raw_label
        measured.adjusted = adjusted
        return measured

    def __getnewargs__(  # type: ignore[override]
        self,
    ) -> tuple[
        int,
        float,
        GradeSource,
        float,
        tuple[tuple[Any, float], ...],
        Any,
        Optional[AdjustedScore],
    ]:
        # A copy or pickle rebuilds it through __new__, which needs every part too.
        return (
            int(self),
            self.score,
            self.source,
            self.raw,
            self.deductions,
            self.raw_label,
            self.adjusted,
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
