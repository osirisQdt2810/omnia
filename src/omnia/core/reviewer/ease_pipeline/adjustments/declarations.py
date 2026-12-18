"""The adjustments declared for the showings on screen: :class:`AdjustmentDeclarations`.

A feature that helps the learner answer (a hint drawn on the question) or asks a harder
question (a Level-2 round) declares a penalty or a reward for the showing on screen (ADR-112,
replacing ADR-094's one-number help penalty). A grader reads the ones that apply to the source
it measured. Nobody learns who declared or why: the declarer does not know who grades, the
grader does not know who helped.

A declaration belongs to one showing (:class:`~..showing.Showing`), so the order in which the
reviewer's hooks run does not matter: one made for another showing is simply not read, and is
dropped when the next question is shown.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from omnia.core.reviewer.ease_pipeline.adjustments.adjustment import Adjustment
from omnia.core.reviewer.ease_pipeline.showing import Showing
from omnia.core.reviewer.ease_pipeline.sources import GradeSource


class AdjustmentDeclarations:
    """Every declarer's adjustments, each for the showing it was declared for."""

    def __init__(self) -> None:
        self._declared: list[tuple[Showing, Adjustment]] = []

    def declare(self, owner: str, showing: Showing, adjustment: Adjustment) -> None:
        """``owner`` adjusts the answer to ``showing`` by ``adjustment``.

        Adds to what ``owner`` declared for the same showing (a hint and a Level-2 reward
        together) and drops what it declared for any other. Declaring an equal adjustment
        again changes nothing, and one worth 0 is not kept: it would change no score.
        """
        owned = adjustment.owned_by(owner)
        self._declared = [
            (declared, kept)
            for declared, kept in self._declared
            if kept.owner != owner or declared == showing
        ]
        if owned.value <= 0.0 or (showing, owned) in self._declared:
            return
        self._declared.append((showing, owned))

    def withdraw(self, owner: str) -> None:
        """Forget every adjustment ``owner`` declared (safe if it made none)."""
        self._declared = [
            (declared, kept) for declared, kept in self._declared if kept.owner != owner
        ]

    def for_showing(self, showing: Showing, source: GradeSource) -> list[Adjustment]:
        """The adjustments declared for ``showing`` that apply to ``source``, in order."""
        return [
            adjustment
            for declared, adjustment in self._declared
            if declared == showing and adjustment.applies_to(source)
        ]

    def keep_only(self, showing: Showing) -> None:
        """A question is shown: drop the declarations made for any other showing."""
        self._declared = [entry for entry in self._declared if entry[0] == showing]

    def clear(self) -> None:
        """Forget every declaration (the reviewer closed)."""
        self._declared.clear()
