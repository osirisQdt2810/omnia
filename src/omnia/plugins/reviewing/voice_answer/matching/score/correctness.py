"""How right a spoken answer was: each key phrase scored, then averaged (pure).

* A key phrase is lined up with the transcript on its own: its words pair with heard words in
  order (other words may sit between them; phrases in any order), a pair counting only at or
  above the Word match threshold (:class:`~..tokens.FuzzyPhoneticScorer`: spelling, word
  forms, sound). Its score is the best line-up's similarities summed ÷ its words; a word left
  unpaired adds 0. "evoke" said is 100%; "resilience" for "resilient" (word
  forms count) is 90%; "deliverd on time" for "delivered on time" is (0.89 + 1 + 1) ÷ 3 = 96%;
  "bounce back" for "bounce back quickly" is 67%.
* Under :data:`PHRASE_FLOOR` (a stray word of a longer phrase) a phrase scores 0. Accepted by
  meaning (Tier 2's "Also check meaning"), 100%.
* correctness = the mean over the key phrases: 1.0 / 0.9 / 0 make 63%.

A short answer the matching strategy accepted lifts the mean to its own score (the share of the
target said × how alike its words were), so an ASR near-miss the strategy heard as the answer
still counts. With graded correctness off, every phrase scores 100% (covered) or 0% and the
strategy's coverage lifts it, as before the spoken score. Without a transcript, a phrase scores
its coverage (the share of its content words heard).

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
)

#: The least share of a longer phrase's words that earns credit (a third of three words does).
PHRASE_FLOOR = 0.34


class Correctness:
    """The correctness factor.

    Args:
        graded: Whether a phrase earns partial credit (else 100% or 0%).
        word_match: The similarity at which a heard word counts as the phrase's word.
        phrase_floor: The least share of a longer phrase that earns credit.
    """

    def __init__(
        self,
        *,
        graded: bool = True,
        word_match: float = ACCEPT,
        phrase_floor: float = PHRASE_FLOOR,
    ) -> None:
        self._graded = graded
        self._word_match = word_match
        self._phrase_floor = phrase_floor

    def phrase_scores(
        self, report: CoverageReport, answer: Optional[SpokenAnswer] = None
    ) -> tuple[float, ...]:
        """Each key phrase's score, 0..1, in the note's order."""
        if not self._graded:
            return tuple(1.0 if p.covered else 0.0 for p in report.phrases)
        transcript = answer.transcript if answer is not None else ""
        language = answer.language if answer is not None else ""
        cleaner = DisfluencyCleaner(language)
        heard = cleaner.clean(transcript).tokens
        scorer = FuzzyPhoneticScorer(
            language,
            forms=answer.stem if answer is not None else True,
            accept=self._word_match,
        )
        scores = []
        for phrase in report.phrases:
            if phrase.how == "meaning" or phrase.meant:
                scores.append(1.0)
                continue
            words = cleaner.words(phrase.phrase)
            share = (
                self._paired(words, heard, scorer) if heard and words else phrase.score
            )
            scores.append(share if share >= self._phrase_floor else 0.0)
        return tuple(scores)

    def _paired(
        self, words: list[str], heard: tuple[str, ...], scorer: FuzzyPhoneticScorer
    ) -> float:
        """The phrase's best line-up in the transcript: similarities summed ÷ its words.

        The phrase's words pair with heard words in order (other words may sit between them,
        and the phrase may sit anywhere among the others); only a pair at or above the Word
        match threshold counts, and the line-up with the highest sum wins. "on time, we
        delivered" for "delivered on time" lines up "on time": 2 ÷ 3.
        """
        best = [0.0] * (len(heard) + 1)
        for word in words:
            row = [0.0]
            for j, said in enumerate(heard, start=1):
                pair = scorer.score(word, said)
                paired = best[j - 1] + pair if pair >= self._word_match else 0.0
                row.append(max(best[j], row[j - 1], paired))
            best = row
        return best[-1] / len(words)

    def value(
        self, report: CoverageReport, answer: Optional[SpokenAnswer] = None
    ) -> float:
        """The mean of :meth:`phrase_scores`, lifted by an accepted short answer (0..1)."""
        scores = self.phrase_scores(report, answer)
        mean = sum(scores) / len(scores) if scores else 0.0
        attempt = report.attempt
        if attempt is None or not attempt.accepted:
            return mean
        lift = attempt.coverage * attempt.score if self._graded else attempt.coverage
        return max(mean, lift)
