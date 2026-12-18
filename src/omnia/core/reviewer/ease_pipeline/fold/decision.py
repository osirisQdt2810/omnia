"""The record of one fold: :class:`EaseStep` per entry that spoke, :class:`EaseDecision` overall.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

from omnia.core.language.i18n import tr
from omnia.core.reviewer.ease_pipeline.adjustments import AdjustedScore
from omnia.core.reviewer.ease_pipeline.fold.measured import EASE_NAMES
from omnia.core.reviewer.ease_pipeline.sources import GradeSource


@dataclass(frozen=True)
class EaseStep:
    """One entry that returned an ease during a fold (None results are not steps).

    Attributes:
        plugin_id: The entry's feature.
        before: The running ease it was handed.
        after: The ease it returned, clamped.
        measured: It measured the answer (a fresh :class:`~.measured.MeasuredEase`).
        score: The measured score (0..1) of a measured step, after its adjustments, else None.
        source: What a measured step was read off, else None.
        raw: The score before the grader's own deductions (a measured step that paid some),
            else None.
        deductions: ``(label, 0..1)`` the grader's own measurement paid, in order
            (self-correction, slow…).
        raw_label: What the score before its deductions is called (``"correct"``), or None.
        adjusted: The penalties and rewards declared for the showing that this grader's score
            took (a measured step), else None.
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
    adjusted: Optional[AdjustedScore] = None

    def words(self) -> str:
        """What the step did, for Grading Status, in the interface language.

        A measured step shows its score and grade, ``"75% · Hard"``; with no adjustment, what
        its own measurement paid on the way, ``"100% − self-correction 25% = 75% · Hard"``
        (``"correct 100% − …"`` when the grader names its raw score). A score the showing
        adjusted shows only its final score (the adjustments are :meth:`adjustment_words`,
        said before the grader, and no score in between is shown). A rule shows the change it
        made (``"Good → Hard"``); ``""`` is a step that changed nothing and measured nothing.
        """
        after = EASE_NAMES.get(self.after, str(self.after))
        if self.score is None:
            if self.after == self.before:
                return ""
            return f"{EASE_NAMES.get(self.before, str(self.before))} → {after}"
        percent = AdjustedScore.percent
        if self.adjustment_words():
            return f"{percent(self.score)} · {after}"
        paid = "".join(
            f" − {tr(label)} {percent(value)}" for label, value in self.deductions
        )
        named = f"{tr(self.raw_label)} " if self.raw_label is not None else ""
        if not paid:
            return f"{named}{percent(self.score)} · {after}"
        raw = self.score if self.raw is None else self.raw
        return f"{named}{percent(raw)}{paid} = {percent(self.score)} · {after}"

    def adjustment_words(self) -> str:
        """The penalties and rewards this grader's score took, ``"penalty (cue hint −5%) ·
        reward (Memory Stages Level 2 +50%)"``; ``""`` for none (ADR-112)."""
        return self.adjusted.words() if self.adjusted is not None else ""


@dataclass(frozen=True)
class EaseDecision:
    """The trace of one fold: what was asked, what came out, and who spoke on the way.

    Attributes:
        card_id: The card's id (``None`` when the card carries none).
        requested: The ease asked for — a button press, or a feature pressing one.
        final: The ease the card is (or, for a preview, would be) graded at.
        steps: Every entry that returned an ease, in fold order.
    """

    card_id: Any
    requested: int
    final: int
    steps: tuple[EaseStep, ...] = ()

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
