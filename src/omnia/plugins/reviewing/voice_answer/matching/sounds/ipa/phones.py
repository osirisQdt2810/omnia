"""How alike two words sound by their IPA (:class:`IpaLikeness`, pure).

Each word's sounds come from the pronouncing dictionary, never from its spelling, stress left out;
a run of words is their sounds one after the other ("in so": /ɪnsoʊ/). The score is ``1 - sounds
changed / the longer side's sounds``: *ensue* /ɪnsu/ against *in so* changes one of four, 0.75.
A word said in several ways is scored by the pair of pronunciations most alike.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from collections.abc import Sequence
from functools import lru_cache
from itertools import islice, product
from typing import Optional

from omnia.core.intelligence.speech.pronunciation.dictionary import (
    PronouncingDictionary,
)
from omnia.core.language.i18n import Text
from omnia.plugins.reviewing.voice_answer.matching.sounds.likeness import (
    SoundLikeness,
    levenshtein_ratio,
)
from omnia.plugins.reviewing.voice_answer.matching.sounds.registry import register_sound

#: The most ways of saying one run that are tried, and the longest run they are: a whole
#: transcript ranked against an item has thousands, and one says as much.
MAX_READINGS, MAX_VARIED = 32, 3
#: One dictionary for every scorer (it never changes, and is unpacked at the first lookup).
_DICTIONARY = PronouncingDictionary()

#: The sound's share of a pair's score unless the card sets another: a little over the spelling's,
#: since a dictionary's sounds are the better witness of what was said (ADR-147).
SOUND_SHARE = 0.6


@register_sound
class IpaLikeness(SoundLikeness):
    """The share of the sounds two words have in common, in order."""

    id = "ipa"
    share = SOUND_SHARE
    label = Text("IPA", "IPA")
    help = Text(
        "Compares the sounds a dictionary gives each word, vowels included",
        "So các âm mà từ điển ghi cho mỗi từ, kể cả nguyên âm",
    )

    def likeness(
        self, expected: Sequence[str], heard: Sequence[str]
    ) -> Optional[float]:
        """See the module docstring; None when the dictionary misses a word of either side."""
        pairs = product(_readings(tuple(expected)), _readings(tuple(heard)))
        return max((levenshtein_ratio(a, b) for a, b in pairs), default=None)


@lru_cache(maxsize=4096)
def _readings(words: tuple[str, ...]) -> tuple[str, ...]:
    """Each way ``words`` are said together (none: a word is not in the dictionary)."""
    said = (_DICTIONARY.pronunciations(word) for word in words)
    most = MAX_READINGS if len(words) <= MAX_VARIED else 1
    return tuple(map("".join, islice(product(*said), most)))
