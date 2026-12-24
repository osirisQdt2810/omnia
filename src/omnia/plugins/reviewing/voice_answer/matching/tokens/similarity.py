"""How alike two spoken words are, by spelling and by sound (pure).

A speech model mishears in two ways: it misspells a word it heard right ("resiliant"), or it
writes another word that sounds close. :class:`FuzzyPhoneticScorer` scores a pair, 0..1, by the
first of these that applies:

* **the same word**: 1.0;
* **homophones** (English only): a pair listed in :class:`~.homophones.Homophones` ("there" /
  "their") scores as two forms of one word (:data:`SAME_WORD`), and so does one word spelled the
  British and the American way ("theatre" / "theater", :class:`~.spellings.Spellings`);
* **form** (English only): two forms of one word ("resilient", "resilience": the same stem,
  :class:`~..coverage.Stemmer`) score :data:`SAME_WORD` when the card lets word forms count
  (its "Reduce words to their stem"), and 0.0 when it does not — then only the word itself is
  the answer, however close the spelling;
* **spelling and sound**: the spelling's normalised Levenshtein ratio (``1 - distance / longer
  length``) weighed with the sound's likeness (:class:`~..sounds.SoundRule`: the algorithm the
  card is set to, and its share; English only). In another language, or when no algorithm can
  read a side (a number), the spelling alone.

It is a real score, never lifted (ADR-147): "in so" for "ensue" is 0.40 by spelling and 0.75 by
sound, so 0.61. :data:`ACCEPT` is the default score at which a heard word counts as the
target word; the learner may set another ("Word match", carried by ``MatchLimits.word_match``), and
the matchers count a pair below it as nothing. Only the rules about one word (a listed
homophone, another spelling, a word form) are raised to that threshold, so a stricter one does not undo them.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Sequence

from omnia.plugins.reviewing.voice_answer.matching.coverage import (
    Stemmer,
    primary_language,
)
from omnia.plugins.reviewing.voice_answer.matching.sounds import (
    DEFAULT_RULE,
    SoundRule,
    levenshtein_ratio,
)
from omnia.plugins.reviewing.voice_answer.matching.tokens.homophones import Homophones
from omnia.plugins.reviewing.voice_answer.matching.tokens.spellings import Spellings

#: A heard word at or above this counts as the word it is compared with.
ACCEPT = 0.8
#: What two forms of one word score when forms count.
SAME_WORD = 0.9


class TokenScorer(ABC):
    """Scores how alike two tokens are (one shared interface for every strategy)."""

    def score(self, expected: str, heard: str) -> float:
        """0..1: 1.0 for the same word, :data:`ACCEPT` and up for a word heard as it."""
        return self.score_run((expected,), (heard,))

    @abstractmethod
    def score_run(self, expected: Sequence[str], heard: Sequence[str]) -> float:
        """The same for words said as one: spelled together, each keeping its own sounds."""


class FuzzyPhoneticScorer(TokenScorer):
    """Word form, else spelling and sound together, as the module docstring describes.

    Args:
        language: The answer's language; the form and sound rules run only in English (or
            ``""``).
        forms: Whether another form of the word counts (the card's "Reduce words to their
            stem").
        accept: The threshold the matcher accepts a word at; :data:`SAME_WORD` is raised to it,
            so a word form, a listed homophone and another spelling stay accepted.
        sound: How the card compares sounds, and how much they weigh.
    """

    def __init__(
        self,
        language: str = "",
        *,
        forms: bool = True,
        accept: float = ACCEPT,
        sound: SoundRule = DEFAULT_RULE,
    ) -> None:
        self._english = primary_language(language) in ("", "en")
        self._forms = forms
        self._stemmer = Stemmer()
        self._homophones = _HOMOPHONES
        self._spellings = Spellings()
        self._same_word = max(SAME_WORD, accept)
        self._sound = sound

    def score_run(self, expected: Sequence[str], heard: Sequence[str]) -> float:
        """1.0 for the same word; else a listed homophone or spelling, the form rule, or spelling
        and sound weighed together."""
        word, said = "".join(expected), "".join(heard)
        if word == said:
            return 1.0
        if self._english and (
            self._homophones.alike(word, said) or self._spellings.same(word, said)
        ):
            return self._same_word
        if self._english and self._stemmer.stem(word) == self._stemmer.stem(said):
            return self._same_word if self._forms else 0.0
        spelling = levenshtein_ratio(word, said)
        return (
            self._sound.score(spelling, expected, heard) if self._english else spelling
        )


#: One table for every scorer (it never changes).
_HOMOPHONES = Homophones()
