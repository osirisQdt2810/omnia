"""How alike two spoken words are, by spelling and by sound (pure).

A speech model mishears in two ways: it misspells a word it heard right ("resiliant"), or it
writes another word that sounds the same ("there" for "their"). :class:`FuzzyPhoneticScorer`
scores both, 0..1:

* **spelling**: the normalised Levenshtein ratio, ``1 - distance / longer length``;
* **form** (English only): two forms of one word ("resilient", "resilience": the same stem,
  :class:`~..coverage.Stemmer`) score :data:`SAME_WORD` when the card lets word forms count
  (its "Reduce words to their stem"), and 0.0 when it does not — then only the word itself is
  the answer, however close the spelling;
* **sound** (English only): the Double Metaphone codes of the two words (the vendored
  ``metaphone`` package, pure Python). When they share a code, the score is lifted to
  :data:`SOUND_ALIKE`, provided the shared code is distinctive enough (at least
  :data:`MIN_CODE` consonant sounds: Metaphone drops vowels, so "fill" and "fell" share
  ``FL``) and the spellings are not far apart (:data:`MIN_SPELLING`);
* **homophones** (English only): a short pair whose code is too short to tell ("there" /
  "their", "time" / "thyme"), listed in :class:`~.homophones.Homophones`, scores as two forms
  of one word (:data:`SAME_WORD`).

:data:`ACCEPT` is the default score at which a heard word counts as the target word; the
learner may set another ("Word match", carried by ``MatchLimits.word_match``). A scorer built for
that threshold keeps sound-alikes and word forms at or above it, so a stricter threshold never
rejects what sounds the same. The thresholds are tuned on the disfluency tests
(``tests/.../matching/strategies``).

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from functools import lru_cache

from metaphone import doublemetaphone

from omnia.plugins.reviewing.voice_answer.matching.coverage import (
    Stemmer,
    primary_language,
)
from omnia.plugins.reviewing.voice_answer.matching.tokens.homophones import Homophones

#: A heard word at or above this counts as the word it is compared with.
ACCEPT = 0.8
#: What two words that sound alike score (above :data:`ACCEPT`, below an exact match).
SOUND_ALIKE = 0.85
#: What two forms of one word score when forms count.
SAME_WORD = 0.9
#: The fewest consonant sounds a shared Metaphone code needs to say "sounds the same".
MIN_CODE = 3
#: The spelling ratio below which sound alone is not trusted.
MIN_SPELLING = 0.4


class TokenScorer(ABC):
    """Scores how alike two tokens are (one shared interface for every strategy)."""

    @abstractmethod
    def score(self, expected: str, heard: str) -> float:
        """0..1: 1.0 for the same word, :data:`ACCEPT` and up for a word heard as it."""


class FuzzyPhoneticScorer(TokenScorer):
    """Spelling plus (in English) form and sound, as the module docstring describes.

    Args:
        language: The answer's language; the form and sound rules run only in English (or
            ``""``).
        forms: Whether another form of the word counts (the card's "Reduce words to their
            stem").
        accept: The threshold the matcher accepts a word at; :data:`SOUND_ALIKE` and
            :data:`SAME_WORD` are raised to it, so they stay accepted.
    """

    def __init__(
        self, language: str = "", *, forms: bool = True, accept: float = ACCEPT
    ) -> None:
        self._english = primary_language(language) in ("", "en")
        self._forms = forms
        self._stemmer = Stemmer()
        self._homophones = _HOMOPHONES
        self._same_word = max(SAME_WORD, accept)
        self._sound_alike = max(SOUND_ALIKE, accept)

    def score(self, expected: str, heard: str) -> float:
        """1.0 for the same word; else the form rule, a listed homophone, or the better of the
        spelling ratio and, when the two sound alike, :data:`SOUND_ALIKE`."""
        if expected == heard:
            return 1.0
        if self._english and self._homophones.alike(expected, heard):
            return self._same_word
        if self._english and self._stemmer.stem(expected) == self._stemmer.stem(heard):
            return self._same_word if self._forms else 0.0
        spelling = levenshtein_ratio(expected, heard)
        if self._english and spelling >= MIN_SPELLING and _sound_alike(expected, heard):
            return max(spelling, self._sound_alike)
        return spelling


#: One table for every scorer (it never changes).
_HOMOPHONES = Homophones()


def levenshtein_ratio(a: str, b: str) -> float:
    """``1 - edit distance / longer length``: 1.0 for equal strings, 0.0 for nothing shared."""
    if not a or not b:
        return 1.0 if a == b else 0.0
    previous = list(range(len(b) + 1))
    for i, char_a in enumerate(a, start=1):
        current = [i]
        for j, char_b in enumerate(b, start=1):
            current.append(
                min(
                    previous[j] + 1,
                    current[j - 1] + 1,
                    previous[j - 1] + (char_a != char_b),
                )
            )
        previous = current
    return 1.0 - previous[-1] / max(len(a), len(b))


@lru_cache(maxsize=4096)
def _codes(word: str) -> frozenset[str]:
    """The word's Double Metaphone codes long enough to tell words apart."""
    return frozenset(code for code in doublemetaphone(word) if len(code) >= MIN_CODE)


def _sound_alike(a: str, b: str) -> bool:
    return bool(_codes(a) & _codes(b))
