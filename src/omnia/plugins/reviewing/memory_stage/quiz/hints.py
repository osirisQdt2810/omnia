"""Cue styles: how a hint shows the answer, and what answering with each one costs (:class:`HintMaker`).

Pure: no ``aqt``/``anki`` imports.

A card asked as a *cue* shows the answer with some of its letters hidden, in one of four styles
the learner picks per card template (or Random, the default):

=============  =======================  =============================
Style          resilient                bounce back
=============  =======================  =============================
fill blanks    ``r e _ i _ _ e _ t``    ``b o _ _ c e   b _ _ k``
first, last    ``r _ _ _ _ _ _ _ t``    ``b _ _ _ _ e   b _ _ k``
first half     ``r e s i _ _ _ _ _``    ``b o u _ _ _   b a _ _``
scramble       ``t i e r l n s i e``    ``e n o c u b   k c a b``
=============  =======================  =============================

Letters are spaced, words are three spaces apart. Which letters fill-blanks hides, and the order
scramble gives, follow a seed (the card and its review count), so a card shows the same hint
however often it is redrawn and a new one at its next review. Two points differ from the first
sketch of these styles: first-half hides every letter after the first half (the sketch dropped
one of "bounce"'s), and scramble shuffles each word in place, keeping the word order.

An answered cue is weighed by its style: the measured score loses the style's penalty
(:class:`CuePenalties`), so a hint that gave more away counts for less.
"""

from __future__ import annotations

import enum
import hashlib
import random
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Optional

#: The stored ``cue_style`` that lets every review pick a style that suits the answer.
RANDOM = "random"
#: An answer with fewer letters gets no hint: the box alone asks for it.
MIN_HINT_LETTERS = 3
#: Up to this many letters, only the styles that keep most of the word apart are suitable.
_SHORT_LETTERS = 4
_MASK = "_"
_WORD_GAP = "   "
_LETTER = re.compile(r"\w", re.UNICODE)


class HintStyle(enum.Enum):
    """How a cue hides the answer's letters."""

    FILL_BLANKS = "fill_blanks"
    FIRST_LAST = "first_last"
    FIRST_HALF = "first_half"
    SCRAMBLE = "scramble"


#: What a measured cue answer loses, by style: the more a style gives away, the more.
DEFAULT_PENALTIES: Mapping[HintStyle, float] = {
    HintStyle.FIRST_LAST: 0.03,
    HintStyle.FILL_BLANKS: 0.05,
    HintStyle.FIRST_HALF: 0.08,
    HintStyle.SCRAMBLE: 0.10,
}


@dataclass(frozen=True)
class CuePenalties:
    """The share of a measured score a cue answer loses, by style (0..1)."""

    values: Mapping[HintStyle, float] = field(
        default_factory=lambda: dict(DEFAULT_PENALTIES)
    )

    @classmethod
    def of(cls, stored: Any) -> CuePenalties:
        """Read ``{style: share}`` leniently: anything unreadable is the default (ADR-010).

        A share is clamped to 0..1 rather than refused: the values are synced settings.
        """
        values = dict(DEFAULT_PENALTIES)
        if isinstance(stored, Mapping):
            for style in HintStyle:
                value = stored.get(style.value)
                if isinstance(value, (int, float)) and not isinstance(value, bool):
                    values[style] = max(0.0, min(1.0, float(value)))
        return cls(values)

    def for_style(self, style: HintStyle) -> float:
        """The penalty of ``style``."""
        return float(self.values.get(style, DEFAULT_PENALTIES[style]))


class HintMaker:
    """Chooses a cue style for one review and draws the hint in it."""

    @staticmethod
    def letters(answer: str) -> int:
        """How many letters (and digits) ``answer`` has."""
        return len(_LETTER.findall(answer))

    def suitable(self, answer: str) -> tuple[HintStyle, ...]:
        """The styles that suit ``answer``: none under 3 letters, two up to 4 letters.

        A 3-4 letter word shown by its first half or scrambled is all but given away.
        """
        count = self.letters(answer)
        if count < MIN_HINT_LETTERS:
            return ()
        if count <= _SHORT_LETTERS:
            return (HintStyle.FILL_BLANKS, HintStyle.FIRST_LAST)
        return tuple(HintStyle)

    def choose(self, setting: str, answer: str, seed: str) -> Optional[HintStyle]:
        """The style for this review: the one set, or a seeded pick of the suitable ones.

        None when the answer is too short for a hint. A setting this version does not know
        reads as Random.
        """
        styles = self.suitable(answer)
        if not styles:
            return None
        fixed = next((s for s in HintStyle if s.value == setting), None)
        if fixed is not None:
            return fixed
        return styles[_seeded(seed, "style") % len(styles)]

    def hint(self, style: HintStyle, text: str, seed: str) -> str:
        """``text`` hinted in ``style``: letters spaced, words three spaces apart."""
        rng = random.Random(_seeded(seed, style.value))
        words = [self._word(style, word, rng) for word in text.split()]
        return _WORD_GAP.join(" ".join(chars) for chars in words if chars)

    @staticmethod
    def _word(style: HintStyle, word: str, rng: random.Random) -> list[str]:
        """One word's characters in ``style`` (punctuation always shown, never moved)."""
        chars = list(word)
        spots = [i for i, c in enumerate(chars) if _LETTER.match(c)]
        if not spots:
            return chars
        if style is HintStyle.SCRAMBLE:
            letters = [chars[i] for i in spots]
            shuffled = letters[:]
            rng.shuffle(shuffled)
            if shuffled == letters and len(set(letters)) > 1:
                shuffled = shuffled[1:] + shuffled[:1]
            for i, letter in zip(spots, shuffled, strict=True):
                chars[i] = letter
            return chars
        if style is HintStyle.FIRST_LAST:
            hidden = spots[1:-1]
        elif style is HintStyle.FIRST_HALF:
            hidden = spots[max(1, len(spots) // 2) :]
        else:
            middle = spots[1:-1]
            count = max(1, round(len(middle) / 2)) if middle else 0
            hidden = rng.sample(middle, count)
        for i in hidden:
            chars[i] = _MASK
        return chars


def _seeded(seed: str, salt: str) -> int:
    """A number that depends only on ``seed`` and ``salt`` (the same after a restart)."""
    return int(hashlib.sha1(f"{seed}\x1f{salt}".encode()).hexdigest()[:12], 16)
