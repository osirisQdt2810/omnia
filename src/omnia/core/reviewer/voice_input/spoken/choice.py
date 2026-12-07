"""Which option was picked, said aloud: its number, its letter, or its own words (pure).

:class:`SpokenChoice` reads, in this order, so the most literal reading wins:

1. **the option's own text**, said as written (case, punctuation and accents aside), or the same
   number in another form ("0.25" for an option "1/4");
2. **a position**: "two", "number two", "B", "option B", "the second one", "câu hai", "đáp án B"
   (:class:`~.spoken_position.SpokenPosition`), numbered as the options are shown;
3. **the option's words, near enough**: the option whose words best match what was said, when
   it matches well and clearly better than the next one. A recogniser rarely writes a sentence
   exactly as the card does, so a near match still picks it; two close options pick neither.

"I don't know" (and "0", "skip", "không biết", "bỏ qua") is :data:`DONT_KNOW`: a card that
offers "0 = I don't know" takes it as that, unless an option is itself called that.
"""

from __future__ import annotations

from collections.abc import Sequence
from difflib import SequenceMatcher
from typing import Optional

from omnia.core.reviewer.voice_input.spoken.number import SpokenNumber
from omnia.core.reviewer.voice_input.spoken.position import (
    LEAD_IN,
    SpokenPosition,
    words_of,
)

#: The pick that says "I don't know" (a card counts it as a wrong answer, never a guess).
DONT_KNOW = -1
#: What a near match must score (0..1), and by how much it must beat the next option.
MATCH_AT_LEAST = 0.6
MATCH_MARGIN = 0.1
#: Said instead of an answer, as words.
DONT_KNOW_PHRASES = frozenset(
    {
        ("i", "don't", "know"),
        ("i", "dont", "know"),
        ("don't", "know"),
        ("no", "idea"),
        ("skip",),
        ("pass",),
        ("không", "biết"),
        ("tôi", "không", "biết"),
        ("em", "không", "biết"),
        ("bỏ", "qua"),
        ("chịu",),
    }
)


class SpokenChoice:
    """Picks the option a learner named (see the module docstring).

    Args:
        language: The answer's language (for numbers, see :class:`SpokenNumber`).
    """

    def __init__(self, language: str = "") -> None:
        self._numbers = SpokenNumber(language)
        self._positions = SpokenPosition(language)

    def pick(self, text: str, options: Sequence[str]) -> Optional[int]:
        """The 0-based option ``text`` names, :data:`DONT_KNOW`, or None (not understood)."""
        said = words_of(text)
        if not said or not options:
            return None
        written = self._written(said, options)
        if written is not None:
            return written  # before "I don't know": an option may be called "pass"
        if tuple(said) in DONT_KNOW_PHRASES:
            return DONT_KNOW
        position = self._positions.of_phrase(text, len(options))
        if position is not None:
            return DONT_KNOW if position == 0 else position - 1
        return self._nearest(said, options)

    def _written(self, said: list[str], options: Sequence[str]) -> Optional[int]:
        """The option said exactly as written, or as the same number."""
        value = self._numbers.parse(" ".join(said))
        for at, option in enumerate(options):
            if words_of(option) == said:
                return at
            if value is not None and self._numbers.parse(option) == value:
                return at
        return None

    @staticmethod
    def _nearest(said: list[str], options: Sequence[str]) -> Optional[int]:
        """The option whose words match best, when it is good and clearly the best."""
        content = [word for word in said if word not in LEAD_IN] or said
        scores = sorted(
            (
                (_similarity(content, words_of(option)), at)
                for at, option in enumerate(options)
            ),
            reverse=True,
        )
        best, at = scores[0]
        runner_up = scores[1][0] if len(scores) > 1 else 0.0
        if best >= MATCH_AT_LEAST and best - runner_up >= MATCH_MARGIN:
            return at
        return None


def _similarity(said: list[str], option: list[str]) -> float:
    """0..1: how well ``said`` matches ``option``, word order and small slips aside.

    The better of two readings: the share of the option's words that were said (what a
    paraphrase keeps), and how alike the two are letter by letter (what a mis-heard word keeps).
    """
    if not option:
        return 0.0
    heard = set(said)
    covered = sum(1 for word in option if word in heard) / len(option)
    spelled = SequenceMatcher(None, " ".join(said), " ".join(option)).ratio()
    return max(covered * min(1.0, len(option) / max(len(said), 1) + 0.5), spelled)
