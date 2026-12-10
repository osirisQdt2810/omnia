"""One showing of a card: :class:`Showing`, what a help penalty is declared for.

A card's id alone is not enough: Again shows the same card again, and a hint given on its first
showing must not cost the next one. Its review count is, since Anki counts every answer: the
same (id, reps) is the same question on screen, an Undo included.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Showing:
    """A card as it is shown once: its id and how many times it was answered before.

    Attributes:
        card_id: The card's id.
        reps: Its review count when shown.
    """

    card_id: int
    reps: int

    @classmethod
    def of(cls, card: Any) -> Showing:
        """The showing of ``card`` now (a card without these reads as 0)."""
        return cls(int(getattr(card, "id", 0) or 0), int(getattr(card, "reps", 0) or 0))
