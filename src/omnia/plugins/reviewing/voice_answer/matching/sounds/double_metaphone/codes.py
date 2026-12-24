"""How alike two words sound by their Double Metaphone codes (:class:`MetaphoneLikeness`, pure).

The vendored ``metaphone`` package turns a word's spelling into the consonant sounds it is likely
to have (*allege* and *elegy*: ``ALJ``; *ensue* and *inso*: ``ANS``), and the score is how alike the
two codes are, letter by letter. It reads any spelling, but a vowel counts only when it opens the
word: *fill* and *fell* are the same code. A word with two codes is scored by the pair most alike.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from collections.abc import Sequence
from functools import lru_cache
from itertools import product
from typing import Optional

from metaphone import doublemetaphone

from omnia.core.language.i18n import Text
from omnia.plugins.reviewing.voice_answer.matching.sounds.likeness import (
    SoundLikeness,
    levenshtein_ratio,
)
from omnia.plugins.reviewing.voice_answer.matching.sounds.registry import register_sound

#: The sound's share of a pair's score: half, the plain average with the spelling (ADR-147).
SOUND_SHARE = 0.5


@register_sound
class MetaphoneLikeness(SoundLikeness):
    """How alike two words' codes are."""

    id = "metaphone"
    share = SOUND_SHARE
    label = Text("Double Metaphone", "Double Metaphone")
    help = Text(
        "Compares the words' consonant codes, read off the spelling; score = half sound, half "
        "spelling",
        "So mã phụ âm của hai từ, suy ra từ chữ viết; điểm = nửa âm, nửa chữ viết",
    )

    def likeness(
        self, expected: Sequence[str], heard: Sequence[str]
    ) -> Optional[float]:
        """See the module docstring; None when a side has no code (a number)."""
        pairs = product(_codes("".join(expected)), _codes("".join(heard)))
        return max((levenshtein_ratio(a, b) for a, b in pairs), default=None)


@lru_cache(maxsize=4096)
def _codes(word: str) -> tuple[str, ...]:
    return tuple(code for code in doublemetaphone(word) if code)
