"""The help an answer was given, as one number: :class:`AnswerPenalties` (ADR-094).

A feature that helps the learner answer (a hint drawn on the question) declares how much the
help is worth, 0..1, for the showing on screen. A grader that wants to know reads one number for
the card, the help of every declarer combined, and scores the answer ``score × (1 − penalty)``.
Nobody learns who declared or why: the declarer does not know who grades, the grader does not
know who helped.

Several declarers combine as independent deductions, ``1 − Π(1 − pᵢ)``: two 10 % hints cost 19 %,
never more than everything. A declaration belongs to one showing (:class:`~.showing.Showing`),
so the order in which the reviewer's hooks run does not matter: one made for another showing is
simply not read, and is dropped when the next question is shown.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from collections.abc import Iterable

from omnia.core.language.i18n import Text
from omnia.core.reviewer.ease_pipeline.showing import Showing


def _clamped(value: float) -> float:
    return max(0.0, min(1.0, float(value)))


class AnswerPenalties:
    """Each declarer's penalty, for the showing it was declared for."""

    #: What the declared help is called where a score shows what it paid.
    LABEL = Text("help", "trợ giúp")

    def __init__(self) -> None:
        self._declared: dict[str, tuple[Showing, float]] = {}

    def declare(self, owner: str, showing: Showing, penalty: float) -> None:
        """``owner`` says the answer to ``showing`` is helped by ``penalty`` (0..1, clamped).

        Replaces ``owner``'s earlier declaration; 0 withdraws it.
        """
        value = _clamped(penalty)
        if value <= 0.0:
            self.withdraw(owner)
            return
        self._declared[owner] = (showing, value)

    def withdraw(self, owner: str) -> None:
        """Forget ``owner``'s declaration (safe if it made none)."""
        self._declared.pop(owner, None)

    def for_showing(self, showing: Showing) -> float:
        """Every declarer's penalty for ``showing``, combined, 0..1 (0: none)."""
        return self.combined(
            value for declared, value in self._declared.values() if declared == showing
        )

    @staticmethod
    def combined(penalties: Iterable[float]) -> float:
        """Penalties as independent deductions, ``1 − Π(1 − pᵢ)``, 0..1: two 10 % cost 19 %.

        The one formula every penalty pays by, for a grader that adds one of its own (Voice
        Answer's self-correction penalty) to the declared help.
        """
        kept = 1.0
        for value in penalties:
            kept *= 1.0 - _clamped(value)
        # Rounded far below anything a percent shows: one declarer's 0.2 reads back as 0.2.
        return _clamped(round(1.0 - kept, 12))

    def keep_only(self, showing: Showing) -> None:
        """A question is shown: drop the declarations made for any other showing."""
        self._declared = {
            owner: entry
            for owner, entry in self._declared.items()
            if entry[0] == showing
        }

    def clear(self) -> None:
        """Forget every declaration (the reviewer closed)."""
        self._declared.clear()
