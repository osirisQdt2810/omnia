"""One judgement of a report: the shortcut, the Answer match and the units, combined: any
right one makes it Correct, the higher score is the correctness, a guess is Incorrect 0.
"""

from __future__ import annotations

import pytest

from omnia.plugins.reviewing.voice_answer.matching.coverage import (
    CoverageReport,
    PhraseResult,
)
from omnia.plugins.reviewing.voice_answer.matching.judging import (
    CORRECT,
    INCORRECT,
    Judgement,
)
from omnia.plugins.reviewing.voice_answer.matching.strategies.strategy import (
    AMBIGUOUS,
    FAIL,
    FLUENT,
    MatchResult,
)


def _units(*scores: float, share: float = 0.6) -> tuple[PhraseResult, ...]:
    return tuple(
        PhraseResult(f"p{i}", score >= share, score if score >= share else 0.0)
        for i, score in enumerate(scores)
    )


class TestTheJudgement:
    def test_the_shortcut_is_correct_and_whole(self):
        assert Judgement.of(CoverageReport(exact=True)) == Judgement(CORRECT, 1.0)

    def test_any_right_matcher_is_correct_and_the_higher_score_counts(self):
        # The answer match is right at 0.85; the key phrases miss one but score 0.9 on average.
        report = CoverageReport(
            phrases=(
                PhraseResult("a", True, 1.0),
                PhraseResult("b", True, 1.0),
                PhraseResult("c", True, 1.0),
                PhraseResult("d", True, 1.0),
                PhraseResult("e", True, 1.0),
                PhraseResult("f", True, 1.0),
                PhraseResult("g", True, 1.0),
                PhraseResult("h", True, 1.0),
                PhraseResult("i", True, 1.0),
                PhraseResult("j", False, 0.0),
            ),
            attempt=MatchResult(FLUENT, score=0.85, coverage=1.0),
            found_exactly=True,
        )

        judgement = Judgement.of(report)

        assert judgement.verdict == CORRECT
        assert judgement.correctness == pytest.approx(0.9)

    def test_none_right_is_incorrect_at_the_higher_score(self):
        report = CoverageReport(
            phrases=_units(1.0, 0.0),
            attempt=MatchResult(FLUENT, score=0.95, coverage=1.0),
            found_exactly=False,
        )

        assert Judgement.of(report) == Judgement(INCORRECT, 0.95)

    def test_a_unit_below_its_share_scores_0_and_is_not_covered(self):
        report = CoverageReport(phrases=_units(0.5))

        assert report.phrases[0] == PhraseResult("p0", False, 0.0)
        assert Judgement.of(report) == Judgement(INCORRECT, 0.0)

    def test_every_unit_covered_is_correct_at_their_mean(self):
        report = CoverageReport(phrases=_units(1.0, 0.8))

        assert Judgement.of(report) == Judgement(CORRECT, pytest.approx(0.9))

    def test_an_answer_match_not_found_scores_0(self):
        report = CoverageReport(attempt=MatchResult(FAIL, score=0.7))

        assert Judgement.of(report) == Judgement(INCORRECT, 0.0)

    def test_a_guess_is_incorrect_and_scores_0(self):
        report = CoverageReport(
            phrases=_units(1.0),
            attempt=MatchResult(AMBIGUOUS, score=1.0, coverage=1.0),
            found_exactly=True,
        )

        assert Judgement.of(report) == Judgement(INCORRECT, 0.0, guess=True)

    def test_nothing_to_judge_by(self):
        assert Judgement.of(None) == Judgement()
        assert Judgement.of(CoverageReport()) == Judgement()
        assert Judgement.of(CoverageReport(unsupported="ja")) == Judgement()
