"""How much of one phrase a transcript said, lined up in order (:class:`PhraseLineUp`, pure).

A phrase (a key phrase, or a long answer without key phrases taken whole) is lined up with the
transcript on its own: its words pair with heard words in order (other words may sit between
them, and the phrase may sit anywhere among the others), a pair counting only at or above the
Word match threshold (:class:`~..tokens.FuzzyPhoneticScorer`: spelling, word forms, sound). Its
score is the best line-up's similarities summed ÷ its words; a word left unpaired adds 0.
"evoke" said is 100%; "resilience" for "resilient" (word forms count) is 90%; "deliverd on time"
for "delivered on time" is (0.94 + 1 + 1) ÷ 3 = 98%; "bounce back" for "bounce back quickly" is
67%. Words written joined or apart pair as well (:class:`~..tokens.SpanScorer`): "lobsterpot"
for "lobster pot" is 100%, each word it covers earning its score.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from omnia.plugins.reviewing.voice_answer.matching.sounds import DEFAULT_RULE, SoundRule
from omnia.plugins.reviewing.voice_answer.matching.tokens import (
    ACCEPT,
    DisfluencyCleaner,
    FuzzyPhoneticScorer,
    SpanScorer,
)


class PhraseLineUp:
    """Scores a phrase against a transcript (see the module docstring).

    Args:
        language: The answer's language (cleaning and the sound rule follow it).
        stem: Whether another form of a word counts (the card's "Reduce words to their stem").
        word_match: The similarity at which a heard word counts as the phrase's word.
        sound_rule: How two words' sounds are compared (:mod:`..sounds`).
    """

    def __init__(
        self,
        language: str = "",
        *,
        stem: bool = True,
        word_match: float = ACCEPT,
        sound_rule: SoundRule = DEFAULT_RULE,
    ) -> None:
        self._cleaner = DisfluencyCleaner(language)
        self._word_match = word_match
        self._spans = SpanScorer(
            FuzzyPhoneticScorer(
                language, forms=stem, accept=word_match, sound=sound_rule
            )
        )

    def score(self, phrase: str, transcript: str) -> float:
        """0..1: ``phrase``'s best line-up in ``transcript`` (0: nothing of it said)."""
        words = self._cleaner.words(phrase)
        # Cleaned for this phrase: a word it says twice in a row ("pom-pom") is kept.
        heard = self._cleaner.clean(transcript, protect=words).tokens
        if not words or not heard:
            return 0.0
        return self._paired(words, heard)

    def _paired(self, words: list[str], heard: tuple[str, ...]) -> float:
        """The phrase's best line-up: similarities summed ÷ its words. "on time, we
        delivered" for "delivered on time" lines up "on time": 2 ÷ 3. A pair may join words
        on either side ("lobsterpot" for "lobster pot"), each phrase word it covers earning
        its similarity."""
        n, m = len(words), len(heard)
        spans = self._spans
        best = [[0.0] * (m + 1) for _ in range(n + 1)]
        for i in range(1, n + 1):
            for j in range(1, m + 1):
                cell = max(best[i - 1][j], best[i][j - 1])
                for said_words, said in spans.shapes:
                    if said_words > i or said > j:
                        continue
                    pair = spans.score(words[i - said_words : i], heard[j - said : j])
                    if pair >= self._word_match:
                        cell = max(
                            cell, best[i - said_words][j - said] + pair * said_words
                        )
                best[i][j] = cell
        return best[n][m] / n
