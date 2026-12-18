"""The coverage grade, adjusted by the matching strategy's verdict on a short answer (pure)."""

from __future__ import annotations

import pytest

from omnia.core.reviewer.ease_pipeline import (
    AdjustmentCombiner,
    DifficultyReward,
    GradeSource,
    HelpPenalty,
)
from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.matching.coverage import (
    CoverageReport,
    PhraseResult,
)
from omnia.plugins.reviewing.voice_answer.matching.grading import (
    EASE_AGAIN,
    EASE_EASY,
    EASE_GOOD,
    EASE_HARD,
    CoverageGrader,
)
from omnia.plugins.reviewing.voice_answer.matching.strategies.strategy import (
    AMBIGUOUS,
    FAIL,
    FLUENT,
    SELF_CORRECTED,
    MatchResult,
)


def _report(covered: bool, verdict: str | None = None, coverage: float = 1.0):
    attempt = (
        # The words said were said exactly: the score is the share said, as a strategy
        # reports it (similarities summed ÷ the target's words).
        MatchResult(
            verdict, score=coverage, coverage=coverage, attempts=2, matched_span=(0, 1)
        )
        if verdict is not None
        else None
    )
    phrase = PhraseResult("resilient", covered, 1.0 if covered else 0.0)
    return CoverageReport(phrases=(phrase,), attempt=attempt)


class TestTheVerdictAdjustsTheBand:
    @pytest.mark.parametrize(
        ("covered", "verdict", "ease"),
        [
            (True, None, EASE_EASY),  # no short answer: the coverage band
            (True, FLUENT, EASE_EASY),
            (False, FLUENT, EASE_EASY),  # a near-miss the strategy accepted
            (True, SELF_CORRECTED, EASE_HARD),
            (True, AMBIGUOUS, EASE_AGAIN),  # a guess, even fully covered
            (False, FAIL, EASE_AGAIN),  # not said: the coverage band
            (True, FAIL, EASE_EASY),
        ],
    )
    def test_the_ease(self, covered, verdict, ease):
        assert int(CoverageGrader().measure(_report(covered, verdict))) == ease

    def test_a_smaller_penalty_keeps_good(self):
        grader = CoverageGrader(self_correction_penalty=0.1)

        assert int(grader.measure(_report(True, SELF_CORRECTED))) == EASE_GOOD

    def test_the_penalty_lowers_a_partial_score_too(self):
        # 60% said, self-corrected: 60% × 0.75 = 45%, under Hard's 50%: Again.
        report = _report(False, SELF_CORRECTED, coverage=0.6)

        assert int(CoverageGrader().measure(report)) == 1

    def test_a_guess_scores_nothing(self):
        assert CoverageGrader().measure(_report(True, AMBIGUOUS)).score == 0.0


class TestTheSetting:
    @pytest.mark.parametrize(("value", "per_try"), [(0.4, True), (0.0, False)])
    def test_the_penalty_reaches_the_grader(self, value, per_try):
        settings = VoiceAnswerSettings(
            self_correction_penalty=value, penalty_per_try=per_try
        )
        grader = CoverageGrader.from_settings(settings)

        assert (grader.self_correction_penalty, grader.penalty_per_try) == (
            value,
            per_try,
        )


class TestTheStatus:
    def test_it_says_self_corrected(self):
        status = CoverageGrader().status(
            "voice_answer", "Voice Answer", _report(True, SELF_CORRECTED)
        )

        assert status.state == "measured: Hard"
        assert "Self-corrected (2 tries)" in status.reason

    def test_a_fluent_answer_adds_nothing(self):
        status = CoverageGrader().status(
            "voice_answer", "Voice Answer", _report(True, FLUENT)
        )

        assert status.reason.startswith("1/1 key phrases (100%);")


class TestEasyOnlyAtAPerfectScore:
    """Easy from 100% is "a perfect score only": the cutoff is inclusive, float-safe."""

    @pytest.mark.parametrize(
        ("score", "ease"),
        [(0.999, EASE_GOOD), (1.0, EASE_EASY), (0.99999999, EASE_EASY)],
    )
    def test_easy_from_1_0(self, score, ease):
        assert CoverageGrader(easy_from=1.0).ease_for(score) == ease

    def test_a_good_cutoff_reached_by_float_dust_is_good(self):
        # 0.1 + 0.7 is 0.7999999999999999 in binary floating point.
        assert CoverageGrader(good_from=0.8).ease_for(0.1 + 0.7) == EASE_GOOD


class TestRepairs:
    """Self-corrected grades, their cap and the per-repair step."""

    @staticmethod
    def _graded(transcript: str, answer: str, **settings):
        from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
        from omnia.plugins.reviewing.voice_answer.matching.checker import AnswerChecker
        from omnia.plugins.reviewing.voice_answer.matching.reference import ModelAnswer

        chosen = VoiceAnswerSettings(grade_from_coverage=True, **settings)
        checker = AnswerChecker(chosen, embedder=lambda: None, llm=lambda: None)
        report = checker.first(
            transcript, ModelAnswer(answer, (answer,), stem=False), "en"
        )
        return CoverageGrader.from_settings(chosen).measure(report)

    def test_headstand_handstand_is_hard(self):
        # The default 25%: 100% × 0.75 = 75%, in the Hard band (50% up to Good's 80%).
        graded = self._graded("Headstand Handstand", "handstand")

        assert (int(graded), graded.score, graded.raw) == (2, 0.75, 1.0)
        assert [p for _label, p in graded.deductions] == [0.25]

    def test_no_repair_keeps_the_grade(self):
        assert int(self._graded("Handstand", "handstand")) == 4

    def test_a_penalty_of_0_is_a_fluent_answer(self):
        graded = self._graded(
            "headstand handstand", "handstand", self_correction_penalty=0.0
        )

        assert (int(graded), graded.score, graded.deductions) == (4, 1.0, ())

    def test_per_key_phrase_it_never_pays_above_the_penalty(self):
        # The same tries on the one phrase's share: capped at the set 25%.
        graded = self._graded(
            "headstand bandstand handstand", "handstand", penalty_per_try=True
        )

        assert graded.score == 0.75

    def test_once_without_per_try_whatever_the_tries(self):
        graded = self._graded("headstand bandstand handstand", "handstand")

        assert graded.score == 0.75

    def test_per_try_never_pays_above_everything(self):
        graded = self._graded(
            "headstand bandstand handstand",
            "handstand",
            self_correction_penalty=1.0,
            penalty_per_try=True,
        )

        assert (int(graded), graded.score) == (1, 0.0)

    def test_over_the_tries_allowed_is_again(self):
        assert (
            int(self._graded("dog cat bird handstand", "handstand", max_attempts=3))
            == 1
        )

    def test_the_global_penalty_decides(self):
        # 100% × 0.9 = 90%: Good.
        graded = self._graded(
            "headstand handstand", "handstand", self_correction_penalty=0.1
        )

        assert int(graded) == 3

    def test_the_declared_help_is_adjusted_after_it(self):
        from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
        from omnia.plugins.reviewing.voice_answer.matching.checker import AnswerChecker
        from omnia.plugins.reviewing.voice_answer.matching.reference import ModelAnswer

        chosen = VoiceAnswerSettings(grade_from_coverage=True)
        checker = AnswerChecker(chosen, embedder=lambda: None, llm=lambda: None)
        report = checker.first(
            "headstand handstand", ModelAnswer("handstand", ("handstand",)), "en"
        )
        hint = HelpPenalty(0.2, {GradeSource.SPOKEN}, "hint")
        graded = CoverageGrader.from_settings(chosen).measure(
            report, adjust=lambda score: AdjustmentCombiner().adjust(score, [hint])
        )

        # 0.75 after the self-correction, then × 0.8: 60%, Hard. The grader's own deduction
        # stays its own; the help is the adjustment.
        assert (int(graded), round(graded.score, 4)) == (2, 0.6)
        assert [round(p, 2) for _label, p in graded.deductions] == [0.25]
        assert graded.adjusted.raw == 0.75 and graded.adjusted.penalty == 0.2

    def test_a_reward_lifts_a_guess_or_an_empty_answer(self):
        reward = DifficultyReward(0.5, {GradeSource.SPOKEN}, "Level 2")
        graded = CoverageGrader().measure(
            None,
            empty=True,
            adjust=lambda score: AdjustmentCombiner().adjust(score, [reward]),
        )

        assert (int(graded), graded.score) == (2, 0.5)
        assert int(CoverageGrader().measure(None, empty=True)) == 1

    def test_its_status_names_the_bands(self):
        assert CoverageGrader().bands() == (
            "Again < 50% ≤ Hard < 80% ≤ Good < 95% ≤ Easy"
        )
