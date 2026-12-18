"""How right a spoken answer was: each key phrase scored, then averaged (pure).

* A key phrase is lined up with the transcript on its own: its words pair with heard words in
  order (other words may sit between them; phrases in any order), a pair counting only at or
  above the Word match threshold (:class:`~..tokens.FuzzyPhoneticScorer`: spelling, word
  forms, sound). Its score is the best line-up's similarities summed ÷ its words; a word left
  unpaired adds 0. "evoke" said is 100%; "resilience" for "resilient" (word
  forms count) is 90%; "deliverd on time" for "delivered on time" is (0.89 + 1 + 1) ÷ 3 = 96%;
  "bounce back" for "bounce back quickly" is 67%. Words written joined or apart pair as well
  (:class:`~..tokens.SpanScorer`): "lobsterpot" for "lobster pot" is 100%, each word it covers
  earning its score.
* Under :data:`PHRASE_FLOOR` (a stray word of a longer phrase, a fixed share) a phrase scores
  0. Accepted by meaning (Tier 2's "Also check meaning"), 100%.
* correctness = the mean over the key phrases: 1.0 / 0.9 / 0 make 63%.

A short answer the matching strategy accepted lifts the mean to its own score: its paired words'
similarities summed ÷ the target's words, which already counts a word left out (9 of 10 words
said exactly: 0.90, never 0.9 × 0.9), so an ASR near-miss the strategy heard as the answer still
counts. Without a transcript, a phrase scores its coverage (the share of its content words
heard).

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from typing import Optional

from omnia.plugins.reviewing.voice_answer.matching.coverage import CoverageReport
from omnia.plugins.reviewing.voice_answer.matching.score.spoken import SpokenAnswer
from omnia.plugins.reviewing.voice_answer.matching.tokens import (
    ACCEPT,
    DisfluencyCleaner,
    FuzzyPhoneticScorer,
    SpanScorer,
)

#: The least share of a longer phrase's words that earns credit (a third of three words does).
PHRASE_FLOOR = 0.34


class Correctness:
    """The correctness factor.

    Args:
        word_match: The similarity at which a heard word counts as the phrase's word.
    """

    def __init__(self, *, word_match: float = ACCEPT) -> None:
        self._word_match = word_match

    def phrase_scores(
        self, report: CoverageReport, answer: Optional[SpokenAnswer] = None
    ) -> tuple[float, ...]:
        """Each key phrase's score, 0..1, in the note's order."""
        transcript = answer.transcript if answer is not None else ""
        language = answer.language if answer is not None else ""
        cleaner = DisfluencyCleaner(language)
        spans = SpanScorer(
            FuzzyPhoneticScorer(
                language,
                forms=answer.stem if answer is not None else True,
                accept=self._word_match,
            )
        )
        scores = []
        for phrase in report.phrases:
            if phrase.how == "meaning" or phrase.meant:
                scores.append(1.0)
                continue
            words = cleaner.words(phrase.phrase)
            # Cleaned for this phrase: a word it says twice in a row ("pom-pom") is kept.
            heard = cleaner.clean(transcript, protect=words).tokens
            share = (
                self._paired(words, heard, spans) if heard and words else phrase.score
            )
            scores.append(share if share >= PHRASE_FLOOR else 0.0)
        return tuple(scores)

    def _paired(
        self, words: list[str], heard: tuple[str, ...], spans: SpanScorer
    ) -> float:
        """The phrase's best line-up in the transcript: similarities summed ÷ its words.

        The phrase's words pair with heard words in order (other words may sit between them,
        and the phrase may sit anywhere among the others); only a pair at or above the Word
        match threshold counts, and the line-up with the highest sum wins. "on time, we
        delivered" for "delivered on time" lines up "on time": 2 ÷ 3. A pair may join words
        on either side ("lobsterpot" for "lobster pot"), each phrase word it covers earning
        its similarity.
        """
        n, m = len(words), len(heard)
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

    def value(
        self, report: CoverageReport, answer: Optional[SpokenAnswer] = None
    ) -> float:
        """The mean of :meth:`phrase_scores`, lifted by an accepted short answer (0..1)."""
        scores = self.phrase_scores(report, answer)
        mean = sum(scores) / len(scores) if scores else 0.0
        attempt = report.attempt
        if attempt is None or not attempt.accepted:
            return mean
        # ``score`` already pays for a missing word; × coverage would pay for it twice.
        return max(mean, attempt.score)
