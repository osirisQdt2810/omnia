"""One judgement of a spoken answer: its verdict and its correctness, read from one report
(:class:`Judgement`, pure).

Everything that says whether an answer was right, and how right, reads this one judgement of
the answer check's report (:meth:`~..checker.AnswerChecker.first`): the spoken verdict and its
clip, Say it again, the early accept at a pause, the items of "Fields whose items move on", and
the grade's correctness. So they can never disagree.

1. **The shortcut**: what was heard is the answer word for word (:class:`.exact.ExactWords`):
   Correct, correctness 1.0.
2. **Answer match**, on an answer of one line of at most 15 words: the matching strategy's find.
   Right when it found the answer and the words it found are the answer itself; it scores its
   strategy score when it found it, else 0; a competing answer said as well is a guess.
3. **Key phrases**, over the card's key phrases, or a long answer without them taken whole (the
   report's units, :mod:`.line_up`): each unit scores its line-up, 0 below its share ("Share of
   a key phrase to say", or "Share of a sentence to say" for a whole answer) and then not
   covered; one Tier 2 accepted by meaning scores 1.0. Right when every unit is covered; it
   scores their mean.
4. Any guess: Incorrect, correctness 0. Else the verdict is Correct when ANY of the two is
   right, and the correctness is the HIGHER of their scores.

A report with neither (a language the check cannot split into words, nothing to compare with)
has no verdict and no correctness. An empty transcript is "no answer": its caller's to say.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

from omnia.plugins.reviewing.voice_answer.matching.strategies import AMBIGUOUS

CORRECT = "correct"
INCORRECT = "incorrect"
NO_ANSWER = "no_answer"


@dataclass(frozen=True)
class Judgement:
    """What one spoken answer came to.

    Attributes:
        verdict: :data:`CORRECT`, :data:`INCORRECT`, :data:`NO_ANSWER`, or None (nothing to
            judge it by).
        correctness: How right it was, 0..1 (None: nothing to judge it by, or no answer).
        guess: A competing answer was said as well: Incorrect, and the grade scores 0.
    """

    verdict: Optional[str] = None
    correctness: Optional[float] = None
    guess: bool = False

    @classmethod
    def of(cls, report: Any) -> Judgement:
        """The judgement of the answer check's ``report`` (a ``CoverageReport``; None: no
        answer was checked)."""
        if report is None or report.unsupported:
            return cls()
        if report.exact:
            return cls(CORRECT, 1.0)
        outcomes: list[tuple[bool, float]] = []
        attempt = report.attempt
        if attempt is not None:
            if attempt.verdict == AMBIGUOUS:
                return cls(INCORRECT, 0.0, guess=True)
            outcomes.append(
                (report.found_exactly, attempt.score if attempt.accepted else 0.0)
            )
        if report.phrases:
            scores = [phrase.score for phrase in report.phrases]
            covered = all(phrase.covered for phrase in report.phrases)
            outcomes.append((covered, sum(scores) / len(scores)))
        if not outcomes:
            return cls()
        right = any(correct for correct, _score in outcomes)
        return cls(
            CORRECT if right else INCORRECT, max(score for _right, score in outcomes)
        )
