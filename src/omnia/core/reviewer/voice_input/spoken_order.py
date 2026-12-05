"""An order said aloud: "three, one, two", "C A B", "ba một hai", "312" (pure).

A card that asks for lines in order numbers (or letters) them as shown; :class:`SpokenOrder`
reads the positions said, one after another, joined by nothing, commas, "then", "and", "rồi",
"sau đó". It reads a whole order only: every line once, so a learner who loses track is asked
again rather than half-answered. "312" is read digit by digit when there are fewer than ten
lines, as a recogniser often writes a run of single digits as one number.
"""

from __future__ import annotations

from typing import Optional

from omnia.core.reviewer.voice_input.spoken_position import SpokenPosition

#: Words between two positions that do not change the order.
_JOINERS = frozenset(
    {
        "then",
        "and",
        "next",
        "after",
        "that",
        "finally",
        "last",
        "rồi",
        "sau",
        "đó",
        "tiếp",
        "theo",
        "và",
        "cuối",
        "cùng",
    }
)


class SpokenOrder:
    """Reads the full order of ``count`` lines from what was said.

    Args:
        language: The answer's language (for numbers, see :class:`SpokenNumber`).
    """

    def __init__(self, language: str = "") -> None:
        self._positions = SpokenPosition(language)

    def sequence(self, text: str, count: int) -> Optional[list[int]]:
        """The 0-based lines in the order said, every line once; None when it is not that."""
        positions: list[int] = []
        words = [w for w in self._positions.position_words(text) if w not in _JOINERS]
        for word in words:
            if word.isdigit() and len(word) > 1 and count < 10:
                found = [self._positions.of_word(digit, count) for digit in word]
            else:
                # Every word must be a position here: "to" can only be "two".
                found = [self._positions.of_word(word, count, sound_alikes=True)]
            if any(position is None or position == 0 for position in found):
                return None
            positions.extend(position for position in found if position)
        if sorted(positions) != list(range(1, count + 1)):
            return None
        return [position - 1 for position in positions]
