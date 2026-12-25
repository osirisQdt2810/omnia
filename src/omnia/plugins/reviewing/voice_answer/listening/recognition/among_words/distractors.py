"""The words Word list hides an answer among (:class:`Distractors`, pure).

A short list of everyday words kept here, not words of the learner's deck: a deck's words can be
the answer's own synonyms, another form of it or another accepted answer, or be rare, and reading
them would need the collection for every take. The words are concrete nouns of two or three
syllables, so an answer is rarely near one; those that are near it are left out, by the same
spelling-and-sound score Word match uses.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

import random
from collections.abc import Sequence

from omnia.plugins.reviewing.voice_answer.matching.tokens import FuzzyPhoneticScorer

WORDS = (
    "basket",
    "bicycle",
    "blanket",
    "candle",
    "chimney",
    "doctor",
    "dolphin",
    "elbow",
    "engine",
    "forest",
    "furniture",
    "gallery",
    "garden",
    "napkin",
    "helmet",
    "island",
    "jacket",
    "kettle",
    "ladder",
    "lemon",
    "market",
    "mirror",
    "mountain",
    "needle",
    "orange",
    "pencil",
    "pillow",
    "rabbit",
    "river",
    "saddle",
    "summer",
    "tiger",
    "umbrella",
    "village",
    "parrot",
    "wagon",
    "window",
    "winter",
    "yellow",
    "zebra",
)
#: A word this alike an answer (spelling and sound, 0..1), or more, is not put beside it.
TOO_ALIKE = 0.5


class Distractors:
    """Picks the words an answer is hidden among.

    Args:
        words: The words to pick from.
    """

    def __init__(self, words: Sequence[str] = WORDS) -> None:
        self._words = tuple(words)
        self._scorer = FuzzyPhoneticScorer("en")

    def beside(self, answers: Sequence[str], count: int) -> list[str]:
        """``count`` words unlike every one of ``answers``; the same ones, in the same order,
        for the same answers, so a card is always heard alike."""
        wanted = [answer.lower() for answer in answers]
        shuffled = random.Random("\n".join(wanted)).sample(
            self._words, len(self._words)
        )
        unlike = (word for word in shuffled if not self._near(word, wanted))
        return [word for _, word in zip(range(count), unlike, strict=False)]

    def _near(self, word: str, answers: Sequence[str]) -> bool:
        return any(self._scorer.score(answer, word) >= TOO_ALIKE for answer in answers)
