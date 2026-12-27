"""Whether a card asks every word by now, or its key phrases: :class:`WordsAsked`. Pure.

Read off the answers the card was given, as Memory Stages reads a card's memory: nothing of its own
is stored, so Undo, a sync and a card moved to another computer are all right by themselves.
"""

from __future__ import annotations

from collections.abc import Iterable

_AGAIN, _GOOD = 1, 3


class WordsAsked:
    """Climbs with a good answer, and falls with a miss."""

    @staticmethod
    def every(answers: Iterable[int]) -> bool:
        """Whether every word is asked after ``answers`` (Again to Easy as 1 to 4, the oldest
        first): from the first Good or Easy on, until an Again; Hard leaves it as it was.
        """
        asks = False
        for ease in answers:
            asks = ease >= _GOOD or (asks and ease != _AGAIN)
        return asks
