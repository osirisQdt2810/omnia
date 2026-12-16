"""The spoken score composed, on the worked examples, banded by the grader (pure)."""

from __future__ import annotations

import pytest

from omnia.core.intelligence.providers.stt.base import TimedWord
from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.matching.checker import AnswerChecker
from omnia.plugins.reviewing.voice_answer.matching.grading import (
    EASE_AGAIN,
    EASE_EASY,
    EASE_GOOD,
    EASE_HARD,
    CoverageGrader,
)
from omnia.plugins.reviewing.voice_answer.matching.reference import ModelAnswer
from omnia.plugins.reviewing.voice_answer.matching.score import (
    ScoreOptions,
    SpokenAnswer,
)

_LISTED = "um… pull through, uh, get over… recover"
#: The listed answer's words as an engine times them: a short pause after "um", a long one
#: (1.5 s) after "over": two fillers and one long pause, three hesitations.
_LISTED_WORDS = (
    TimedWord("um…", 0.0, 0.3),
    TimedWord("pull", 1.0, 1.2),
    TimedWord("through,", 1.2, 1.5),
    TimedWord("uh,", 1.7, 1.9),
    TimedWord("get", 2.0, 2.2),
    TimedWord("over…", 2.2, 2.5),
    TimedWord("recover", 4.0, 4.5),
)


def _graded(
    transcript: str,
    answer: str,
    phrases: tuple[str, ...],
    latency_s=None,
    words=(),
    **settings,
):
    chosen = VoiceAnswerSettings(grade_from_coverage=True, **settings)
    checker = AnswerChecker(chosen, embedder=lambda: None, llm=lambda: None)
    model = ModelAnswer(answer, phrases, stem=False)
    report = checker.first(transcript, model, "en")
    spoken = SpokenAnswer(transcript, "en", False, latency_s, tuple(words))
    return CoverageGrader.from_settings(chosen).measure(report, spoken=spoken)


class TestTheWorkedExamples:
    """Defaults: grace 2 s (+0.5 s per extra key phrase), 75% at the 6 s wait, one free
    hesitation per key phrase then 5%."""

    def test_a_listed_answer_within_its_grace_is_100_percent_easy(self):
        # Three key phrases: 3 s of grace. Three hesitations, three free.
        graded = _graded(
            _LISTED,
            "pull through, get over, recover",
            ("pull through", "get over", "recover"),
            3.0,
            _LISTED_WORDS,
        )

        assert (int(graded), round(graded.score, 4)) == (EASE_EASY, 1.0)

    def test_the_same_at_the_wait_is_75_percent_hard(self):
        graded = _graded(
            _LISTED,
            "pull through, get over, recover",
            ("pull through", "get over", "recover"),
            7.0,
            _LISTED_WORDS,
        )

        assert (int(graded), round(graded.score, 2)) == (EASE_HARD, 0.75)

    def test_without_word_timings_each_ellipsis_is_a_pause(self):
        # Four hesitations (um, …, uh, …), three free: −5%.
        graded = _graded(
            _LISTED,
            "pull through, get over, recover",
            ("pull through", "get over", "recover"),
            3.0,
        )

        assert (int(graded), round(graded.score, 4)) == (EASE_EASY, 0.95)

    @pytest.mark.parametrize(
        ("latency", "ease", "score"),
        [(1.2, EASE_EASY, 1.0), (4.0, EASE_GOOD, 0.875)],
    )
    def test_a_single_word(self, latency, ease, score):
        graded = _graded("evoke", "evoke", ("evoke",), latency)

        assert (int(graded), round(graded.score, 4)) == (ease, score)

    def test_um_pause_evoke_at_6_s_is_hard(self):
        # 0.75 (speed at the wait) × 0.95 (a filler and a pause, one free) = 71%.
        graded = _graded("Um... evoke", "evoke", ("evoke",), 6.0)

        assert (int(graded), round(graded.score, 4)) == (EASE_HARD, 0.7125)

    def test_the_wait_is_the_recording_setting(self):
        graded = _graded("evoke", "evoke", ("evoke",), 4.0, start_timeout_seconds=10.0)

        assert graded.score == 0.9375

    def test_the_fold_record_names_each_part(self):
        graded = _graded("Um... evoke", "evoke", ("evoke",), 6.0)

        assert [str(label) for label, _paid in graded.deductions] == [
            "speed",
            "hesitation",
        ]
        assert (str(graded.raw_label), graded.raw) == ("correct", 1.0)


class TestRepeatedWrongWord:
    """Card 1497443513325 regression: "hacksaw" heard as "Hackstar. Hackstar. Hackstar."
    (word match 0.80, the maintainer's own setting)."""

    def test_three_failed_tries_of_the_same_wrong_word_score_zero(self):
        graded = _graded(
            "Hackstar. Hackstar. Hackstar.",
            "hacksaw",
            ("hacksaw",),
            1.2,
            word_match=0.8,
        )

        assert (int(graded), graded.score) == (EASE_AGAIN, 0.0)
        assert not any(
            str(label) == "self-correction" for label, _ in graded.deductions
        )

    def test_two_wrong_tries_then_the_right_word_is_self_corrected(self):
        # Each "Hackstar." is its own try (a full stop, not a stutter): 2 wrong tries before
        # the accepted "Hacksaw.", so the self-correction penalty (25%, per-phrase, once) is
        # paid once, not de-duplicated away by the cleaner's immediate-repeat collapse.
        chosen = VoiceAnswerSettings(
            grade_from_coverage=True, word_match=0.8, stem=False
        )
        checker = AnswerChecker(chosen, embedder=lambda: None, llm=lambda: None)
        report = checker.first(
            "Hackstar. Hackstar. Hacksaw.", ModelAnswer("hacksaw", ("hacksaw",)), "en"
        )
        graded = CoverageGrader.from_settings(chosen).measure(
            report,
            spoken=SpokenAnswer("Hackstar. Hackstar. Hacksaw.", "en", False, 1.2),
        )

        assert report.attempt is not None and report.attempt.attempts == 3
        assert (int(graded), graded.score) == (EASE_HARD, 0.75)


class TestTheSwitches:
    def test_every_factor_off_is_the_old_grade(self):
        graded = _graded(
            "Um... uh... er... evoke",
            "evoke",
            ("evoke",),
            9.0,
            score_speed=False,
            score_hesitation=False,
            graded_correctness=False,
        )

        assert (int(graded), graded.score, graded.deductions) == (EASE_EASY, 1.0, ())

    def test_an_unknown_latency_costs_nothing(self):
        graded = _graded("evoke", "evoke", ("evoke",), None)

        assert graded.score == 1.0

    def test_the_knobs_reach_the_options(self):
        settings = VoiceAnswerSettings(
            grace_seconds=1.0,
            grace_per_extra_phrase_seconds=0.25,
            slow_floor=0.5,
            start_timeout_seconds=8.0,
            hesitation_cost=0.1,
            phrase_credit_floor=0.5,
        )
        options = ScoreOptions.from_settings(settings)

        assert (
            options.grace_s,
            options.grace_per_extra_phrase_s,
            options.slow_floor,
            options.wait_s,
        ) == (1.0, 0.25, 0.5, 8.0)
        assert (options.hesitation_cost, options.phrase_floor) == (0.1, 0.5)


class TestTheBreakdown:
    def test_grading_status_shows_it(self):
        chosen = VoiceAnswerSettings(grade_from_coverage=True)
        checker = AnswerChecker(chosen, embedder=lambda: None, llm=lambda: None)
        report = checker.first("evoke", ModelAnswer("evoke", ("evoke",)), "en")
        status = CoverageGrader.from_settings(chosen).status(
            "voice_answer",
            "Voice Answer",
            report,
            spoken=SpokenAnswer("um, uh, evoke", "en", True, 4.0),
        )

        assert (
            "correct 100% × speed 0.88 × hesitation 0.95 × self-correction 1.00 = 83% "
            "→ Good"
        ) in status.reason

    def test_a_guess_has_none(self):
        from omnia.plugins.reviewing.voice_answer.matching.score.spoken import (
            SpokenScore,
        )

        assert SpokenScore(guess=True).breakdown("", "") == ""

    def test_every_factor_is_listed_even_at_1_00(self):
        from omnia.plugins.reviewing.voice_answer.matching.score.spoken import (
            SpokenScore,
        )

        # No deduction anywhere but correctness (the hacksaw/hackstar card): hesitation and
        # self-correction still show their 1.00, so the formula is visible.
        score = SpokenScore(correctness=0.0, speed=0.75)

        assert score.breakdown("self-correction", "help") == (
            "correct 0% × speed 0.75 × hesitation 1.00 × self-correction 1.00 = 0%"
        )
