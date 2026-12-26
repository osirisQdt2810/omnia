"""One given answer graded for another feature: :class:`AnswerMarks`.

A grader measures the answer the card on screen was given. A feature that asks a card's question
itself, in steps, has several answers on one card, and needs each of them graded as that grader
grades a card's one answer: by the card's own bands, with the showing's penalties and rewards. It
must not import the grader (ADR-019), so the seam is declared here:

* **the provider** (Answer Grading, while it is on) implements :class:`AnswerMarks` and publishes
  it under :data:`ANSWER_MARKS`, withdrawing it when it is turned off;
* **a consumer** finds it with :meth:`AnswerMarks.lookup`; None: nothing grades a typed or picked
  answer now.

A mark is only handed back: it is never staged on the card, whose grade stays the consumer's to
register on the pipeline.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Sequence
from typing import Any, ClassVar, Optional

from omnia.core.components.services import lookup, provide, revoke
from omnia.core.reviewer.ease_pipeline.fold import MeasuredEase

#: The service name the provider publishes under while it is on.
ANSWER_MARKS = "answer_marks"


class AnswerMarks(ABC):
    """Grades one given answer by the bands a card reads."""

    #: The name it is published under.
    NAME: ClassVar[str] = ANSWER_MARKS

    @abstractmethod
    def typed(
        self, card: Any, expected: Sequence[str], text: str, *, loose: bool = False
    ) -> Optional[MeasuredEase]:
        """The grade ``text`` earns on ``card``.

        Args:
            card: The card on screen, whose bands are read.
            expected: Every answer that counts; the closest one is compared with.
            text: What was typed (``""``: nothing).
            loose: Punctuation does not count (a whole sentence typed from hearing it).

        Returns:
            None when typed answers grade nothing on ``card``, or in the band it falls in.
        """

    @abstractmethod
    def choice(self, card: Any, right: bool, elapsed_ms: int) -> Optional[MeasuredEase]:
        """The grade one pick earns on ``card``, made in ``elapsed_ms``; None when picks grade
        nothing there."""

    def share(self, card: Any, share: float) -> Optional[MeasuredEase]:
        """The grade ``share`` (0..1) right of one answer earns on ``card``, by the bands a
        choice is graded with: a free answer is right in so many of the things it is checked
        for. It may be asked again for the same answer (the learner corrects a check), so
        nothing is kept of it. None when nothing grades it (the default)."""
        return None

    # --- the service --------------------------------------------------------------------
    def publish(self) -> None:
        """Offer this provider to every consumer (replacing an earlier one)."""
        provide(self.NAME, self)

    def withdraw(self) -> None:
        """Stop offering it; harmless when another provider has taken its place."""
        if lookup(self.NAME) is self:
            revoke(self.NAME)

    @classmethod
    def lookup(cls) -> Optional[AnswerMarks]:
        """The provider offered now, or None (nothing grades a given answer)."""
        found = lookup(cls.NAME)
        return found if isinstance(found, AnswerMarks) else None
