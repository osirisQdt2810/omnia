"""Whether the sounds heard can be the answer at all: :class:`SoundGate` (pure).

By sounds (a phoneme model, omnia-infer 1.4) each candidate's score is its MEAN log-likelihood
per phoneme. A long answer whose extra phonemes the model forces onto silence or noise can then
score close to a short word that was really said, and pass the ratio: "D'oh." /d oʊ/ was
accepted as "Dolphin.", "So, so." /s oʊ s oʊ/ as "Swipe.". The model also says which phonemes it
actually recognised in the take (``ScoreSheet.heard``), and each candidate's own; a candidate is
weighed by the ratio only when those are close:

* their **edit similarity** (1 − the phoneme edit distance over the longer sequence) is at least
  :data:`MIN_SIMILARITY`. A vowel heard as another vowel costs 0.4 to 0.9 of an edit, the nearer
  the two the less (:class:`~omnia.core.intelligence.speech.pronunciation.phonemes.PhoneFeatures`),
  since accents and the model itself move vowels: "ensue" heard as /ɪ n s iː/ is still "ensue". A
  consonant costs a whole edit, however near: *crab* and *crap* differ by that alone;
* their **lengths** are within :data:`MAX_LENGTH_GAP` of the candidate's.

The gate only says what is possible: "in so" /ɪ n s oʊ/ is near enough to /ɛ n s uː/ to be
weighed, and the ratio then turns it down.

A real slip of the speech model passes: "Pounds." heard as /p aʊ n s/ is exactly "Pounce.". A
candidate whose phonemes the model could not read (a word its G2P does not know), or a take with
none heard, cannot be confirmed and is not accepted.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from collections.abc import Sequence
from functools import lru_cache

from omnia.core.intelligence.speech.pronunciation.phonemes import (
    PhoneFeatures,
    PhonemeInventory,
)

#: The least phoneme edit similarity between what was heard and a candidate.
MIN_SIMILARITY = 0.6
#: How far the heard phonemes' count may be from a candidate's, as a share of the candidate's.
MAX_LENGTH_GAP = 0.4
#: What a vowel heard as another costs, in edits: the first plus the second times how far apart
#: they are (0..1), as :class:`~omnia.core.intelligence.speech.pronunciation.phonemes.PhonemeAligner`
#: weighs a swap.
VOWEL_NEAR, VOWEL_SPREAD = 0.4, 0.5
_FEATURES = PhoneFeatures()
_INVENTORY = PhonemeInventory()


class SoundGate:
    """Screens the candidates of a sounds model's scores by the phonemes it recognised."""

    def __init__(
        self,
        min_similarity: float = MIN_SIMILARITY,
        max_length_gap: float = MAX_LENGTH_GAP,
    ) -> None:
        self._min_similarity = min_similarity
        self._max_length_gap = max_length_gap

    def fits(self, candidate: Sequence[str], heard: Sequence[str]) -> bool:
        """Whether ``heard`` phonemes can be ``candidate``'s (both in the model's alphabet)."""
        if not candidate or not heard:
            return False
        if abs(len(heard) - len(candidate)) > self._max_length_gap * len(candidate):
            return False
        return self.similarity(candidate, heard) >= self._min_similarity

    @staticmethod
    def similarity(left: Sequence[str], right: Sequence[str]) -> float:
        """1 − the edit distance between two phoneme sequences over the longer one's length, a
        near vowel counting as less than an edit."""
        longest = max(len(left), len(right))
        if not longest:
            return 1.0
        previous = [float(j) for j in range(len(right) + 1)]
        for i, a in enumerate(left, 1):
            current = [float(i)]
            for j, b in enumerate(right, 1):
                current.append(
                    min(
                        previous[j] + 1,
                        current[j - 1] + 1,
                        previous[j - 1] + _swap(a, b),
                    )
                )
            previous = current
        return 1.0 - previous[-1] / longest

    def screen(
        self,
        scores: Sequence[float],
        phonemes: Sequence[Sequence[str]],
        heard: Sequence[str],
    ) -> list[float]:
        """``scores``, with every candidate after the first (the transcript itself, kept as
        it is) whose own phonemes do not fit the heard phonemes made unlikely (``-inf``): only
        the candidates that fit can be accepted.
        """
        screened = [float(scores[0])] if scores else []
        for index, score in enumerate(scores[1:], 1):
            own = phonemes[index] if index < len(phonemes) else ()
            screened.append(float(score) if self.fits(own, heard) else float("-inf"))
        return screened


@lru_cache(maxsize=4096)
def _swap(a: str, b: str) -> float:
    """What hearing ``b`` for ``a`` costs, in edits."""
    if a == b:
        return 0.0
    # By broad symbol; one that is two sounds ("ɑːɹ") by its first, the vowel.
    first, second = ((_INVENTORY.keys(symbol) or (symbol,))[0] for symbol in (a, b))
    if not (_FEATURES.is_vowel(first) and _FEATURES.is_vowel(second)):
        return 1.0
    return VOWEL_NEAR + VOWEL_SPREAD * _FEATURES.distance(first, second)
