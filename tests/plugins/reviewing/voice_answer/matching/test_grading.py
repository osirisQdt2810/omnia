"""The coverage grade, adjusted by the matching strategy's verdict on a short answer (pure)."""

from __future__ import annotations

import pytest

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
from omnia.plugins.reviewing.voice_answer.matching.strategies.contract import (
    AMBIGUOUS,
    FAIL,
    FLUENT,
    SELF_CORRECTED,
    MatchResult,
)


def _report(covered: bool, verdict: str | None = None, coverage: float = 1.0):
    attempt = (
        MatchResult(verdict, coverage=coverage, attempts=2, matched_span=(0, 1))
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

    def test_self_corrected_can_be_capped_at_good(self):
        grader = CoverageGrader(self_corrected=EASE_GOOD)

        assert int(grader.measure(_report(True, SELF_CORRECTED))) == EASE_GOOD

    def test_self_corrected_never_raises_a_lower_band(self):
        # A phrase only partly said: Hard by coverage stays Hard with a Good cap.
        grader = CoverageGrader(self_corrected=EASE_GOOD)
        report = _report(False, SELF_CORRECTED, coverage=0.6)

        assert int(grader.measure(report)) == EASE_HARD

    def test_a_guess_scores_nothing(self):
        assert CoverageGrader().measure(_report(True, AMBIGUOUS)).score == 0.0


class TestTheSetting:
    @pytest.mark.parametrize(
        ("value", "cap"), [("hard", EASE_HARD), ("good", EASE_GOOD), ("odd", EASE_HARD)]
    )
    def test_self_corrected_grade_reaches_the_grader(self, value, cap):
        settings = VoiceAnswerSettings(self_corrected_grade=value)

        assert CoverageGrader.from_settings(settings).self_corrected == cap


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


class TestRepairs:
    """Self-corrected grades, their cap and the per-repair step."""

    @staticmethod
    def _graded(transcript: str, answer: str, setup=None, **settings):
        from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
        from omnia.plugins.reviewing.voice_answer.matching.checker import AnswerChecker
        from omnia.plugins.reviewing.voice_answer.matching.reference import ModelAnswer

        chosen = VoiceAnswerSettings(grade_from_coverage=True, **settings)
        checker = AnswerChecker(chosen, embedder=lambda: None, llm=lambda: None)
        report = checker.first(
            transcript, ModelAnswer(answer, (answer,), stem=False), "en", setup
        )
        return CoverageGrader.from_settings(chosen).measure(report, setup=setup)

    def test_headstand_handstand_is_hard(self):
        assert int(self._graded("Headstand Handstand", "handstand")) == 2

    def test_no_repair_keeps_the_grade(self):
        assert int(self._graded("Handstand", "handstand")) == 4

    def test_two_repairs_reach_the_per_repair_step(self):
        # Three tries (two repairs), Good at most, one step lower every two repairs: Hard.
        assert (
            int(
                self._graded(
                    "headstand bandstand handstand",
                    "handstand",
                    self_corrected_grade="good",
                    repair_step=2,
                )
            )
            == 2
        )

    def test_one_repair_is_under_the_step(self):
        assert (
            int(
                self._graded(
                    "headstand handstand",
                    "handstand",
                    self_corrected_grade="good",
                    repair_step=2,
                )
            )
            == 3
        )

    def test_over_the_tries_allowed_is_again(self):
        assert (
            int(self._graded("dog cat bird handstand", "handstand", max_attempts=3))
            == 1
        )

    def test_a_cards_own_penalty_wins(self):
        from omnia.plugins.reviewing.voice_answer.cards.match_setup import MatchSetup
        from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings

        setup = MatchSetup.of(
            VoiceAnswerSettings(),
            {"match_override": True, "self_corrected_grade": "good"},
        )

        assert int(self._graded("headstand handstand", "handstand", setup)) == 3
