"""Each factor of the spoken score on its own (pure)."""

from __future__ import annotations

import pytest

from omnia.core.intelligence.providers.stt.provider import TimedWord
from omnia.plugins.reviewing.voice_answer.matching.coverage import (
    CoverageReport,
    PhraseResult,
)
from omnia.plugins.reviewing.voice_answer.matching.score import SpokenAnswer
from omnia.plugins.reviewing.voice_answer.matching.score.correctness import Correctness
from omnia.plugins.reviewing.voice_answer.matching.score.hesitation import (
    HesitationFactor,
)
from omnia.plugins.reviewing.voice_answer.matching.score.self_correction import (
    SelfCorrectionFactor,
)
from omnia.plugins.reviewing.voice_answer.matching.score.speed import SpeedFactor
from omnia.plugins.reviewing.voice_answer.matching.strategies.strategy import (
    FLUENT,
    SELF_CORRECTED,
    MatchResult,
)


def _report(*phrases: tuple[str, bool], attempt=None, how: str = "words"):
    return CoverageReport(
        phrases=tuple(
            PhraseResult(text, covered, 1.0 if covered else 0.0, how if covered else "")
            for text, covered in phrases
        ),
        attempt=attempt,
    )


class TestCorrectness:
    def test_three_phrases_at_1_0_9_and_0_average_to_63_percent(self):
        report = _report(("recover", True), ("resilient", True), ("bounce back", False))
        answer = SpokenAnswer("recover and resilience", "en", stem=True)

        scores = Correctness().phrase_scores(report, answer)

        assert scores == (1.0, 0.9, 0.0)
        assert round(Correctness().value(report, answer), 2) == 0.63

    def test_a_one_word_phrase_scores_its_similarity_not_1(self):
        # "invested" for "invest": the same word in another form, 90%.
        report = _report(("invest", True))

        assert Correctness().value(report, SpokenAnswer("invested")) == 0.9

    def test_below_the_word_match_it_is_0(self):
        report = _report(("handstand", False))

        assert Correctness().value(report, SpokenAnswer("headstand")) == 0.0

    def test_a_phrase_accepted_by_meaning_scores_1(self):
        report = _report(("recover", True), how="meaning")

        assert Correctness().value(report, SpokenAnswer("get well")) == 1.0

    def test_a_longer_phrase_earns_the_share_said(self):
        report = CoverageReport(
            phrases=(
                PhraseResult("bounce back quickly", True, 2 / 3, "words"),
                PhraseResult("pull through", True, 1.0, "words"),
            )
        )

        scores = Correctness().phrase_scores(
            report, SpokenAnswer("bounce back, pull through")
        )

        assert [round(score, 2) for score in scores] == [0.67, 1.0]

    def test_a_longer_phrase_sums_its_words_similarities(self):
        # "deliverd" for "delivered": 1 − 1/9 = 0.89; (0.89 + 1 + 1) ÷ 3 = 0.96.
        report = CoverageReport(phrases=(PhraseResult("delivered on time", True, 1.0),))

        score = Correctness().value(report, SpokenAnswer("deliverd on time"))

        assert round(score, 2) == 0.96

    def test_a_heard_word_pairs_once(self):
        report = CoverageReport(phrases=(PhraseResult("on and on", True, 1.0),))

        assert round(Correctness().value(report, SpokenAnswer("on and")), 2) == 0.67

    def test_under_the_floor_a_longer_phrase_earns_nothing(self):
        report = CoverageReport(
            phrases=(PhraseResult("bounce back quickly", False, 1 / 3),)
        )

        assert Correctness().value(report, SpokenAnswer("back")) == 0.0
        assert Correctness().value(report) == 0.0
        two = CoverageReport(
            phrases=(PhraseResult("bounce back quickly", False, 2 / 3),)
        )
        assert Correctness().value(two) == pytest.approx(2 / 3)

    def test_without_a_transcript_the_report_decides(self):
        assert Correctness().value(_report(("invest", True))) == 1.0

    def test_an_accepted_answer_lifts_the_mean_to_its_own_score(self):
        attempt = MatchResult(FLUENT, score=0.85, coverage=1.0)
        report = _report(("handstand", False), attempt=attempt)

        assert Correctness().value(report, SpokenAnswer("hands")) == 0.85

    _AT_ELEVEN = "the meeting was moved to friday at eleven in the morning"
    _SAID = "the meeting was moved to friday eleven in the morning"  # 10 of 11 words

    def _checked(self, key_phrases):
        from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
        from omnia.plugins.reviewing.voice_answer.matching.checker import AnswerChecker
        from omnia.plugins.reviewing.voice_answer.matching.reference import ModelAnswer

        checker = AnswerChecker(
            VoiceAnswerSettings(), embedder=lambda: None, llm=lambda: None
        )
        answer = ModelAnswer(self._AT_ELEVEN, key_phrases)
        return checker.first(self._SAID, answer, "en")

    def test_with_key_phrases_it_is_the_better_of_their_mean_and_the_answer_match(self):
        report = self._checked(("moved to friday", "at eleven", "in the morning"))
        spoken = SpokenAnswer(self._SAID, "en")

        # A = (1 + 0.5 + 1) ÷ 3 = 0.83; B = 10 ÷ 11 = 0.91: max(A, B).
        mean = sum(Correctness().phrase_scores(report, spoken)) / 3
        assert round(mean, 2) == 0.83
        assert round(Correctness().value(report, spoken), 2) == 0.91

    def test_without_key_phrases_it_is_the_answer_match(self):
        report = self._checked(())

        assert (
            round(Correctness().value(report, SpokenAnswer(self._SAID, "en")), 2)
            == 0.91
        )
        assert round(report.grade_score, 2) == 0.91
        assert report.summary() == "answer match 91%"

    def test_a_missing_word_is_paid_for_once(self):
        # 9 of 10 words said exactly: the strategy's score is 9 ÷ 10 = 0.90 and already counts
        # the missing word; × its coverage (0.9) would make it 0.81.
        attempt = MatchResult(FLUENT, score=0.9, coverage=0.9)
        report = _report(("a ten word sentence", False), attempt=attempt)

        assert Correctness().value(report) == 0.9

    def test_the_strategys_score_for_nine_of_ten_words_is_nine_tenths(self):
        from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
        from omnia.plugins.reviewing.voice_answer.matching.checker import AnswerChecker
        from omnia.plugins.reviewing.voice_answer.matching.reference import ModelAnswer

        target = "we shipped the new release to every customer on friday"
        said = "we shipped the new release to every customer friday"
        checker = AnswerChecker(
            VoiceAnswerSettings(), embedder=lambda: None, llm=lambda: None
        )

        attempt = checker.attempt(said, ModelAnswer(target, ()), "en")

        assert attempt is not None and attempt.accepted
        report = _report(("x", False), attempt=attempt)
        assert round(Correctness().value(report), 2) == 0.9


class TestSpeed:
    @pytest.mark.parametrize(
        ("latency", "factor"),
        [
            (None, 1.0),
            (1.2, 1.0),
            (2.0, 1.0),
            (3.0, 0.9375),
            (4.0, 0.875),
            (6.0, 0.75),
            (20.0, 0.75),
        ],
    )
    def test_grace_then_a_line_to_the_floor_at_the_wait(self, latency, factor):
        # Grace 2 s, floor 0.75 at the 6 s "Wait for you to speak".
        assert round(SpeedFactor().value(latency), 4) == factor

    def test_the_wait_is_the_learners_own(self):
        # Wait 10 s: 4 s is a quarter of the way from the grace (2 s) to it.
        assert SpeedFactor(wait_s=10.0).value(4.0) == 0.9375

    def test_each_extra_key_phrase_adds_grace(self):
        speed = SpeedFactor()

        assert speed.grace(3) == 3.0
        assert speed.value(3.0, phrases=3) == 1.0
        assert speed.value(4.5, phrases=3) == 0.875

    def test_no_extra_grace_is_one_fixed_grace(self):
        assert SpeedFactor(grace_per_extra_phrase_s=0.0).grace(4) == 2.0

    def test_a_wait_within_the_grace_is_a_step(self):
        assert SpeedFactor(4.0, 0.5, wait_s=3.0).value(4.5) == 0.5


class TestHesitation:
    @pytest.mark.parametrize(
        ("transcript", "count"),
        [
            ("evoke", 0),
            ("um evoke", 1),
            ("Um... evoke", 2),  # a filler and a long pause
            ("um… pull through, uh, get over… recover", 4),
            ("sooo evoke", 1),  # a stretched sound
            ("evoke...", 0),  # an ellipsis at the end is where it stopped
        ],
    )
    def test_it_counts_fillers_pauses_and_stretched_sounds(self, transcript, count):
        assert HesitationFactor().count(transcript) == count

    def test_word_timings_decide_the_pauses_when_given(self):
        words = (
            TimedWord("um", 0.0, 0.3),
            TimedWord("evoke", 1.0, 1.4),  # 0.7 s: not long
            TimedWord("evocation", 3.0, 3.5),  # 1.6 s: long
        )

        assert HesitationFactor().count("um… evoke… evocation", words) == 2

    def test_the_long_pause_is_a_setting(self):
        words = (TimedWord("evoke", 0.0, 0.4), TimedWord("evocation", 1.1, 1.5))

        assert HesitationFactor(long_pause_s=0.5).count("evoke evocation", words) == 1
        assert HesitationFactor().count("evoke evocation", words) == 0

    @pytest.mark.parametrize(
        ("hesitations", "phrases", "penalty"),
        [(1, 1, 0.0), (2, 1, 0.05), (3, 3, 0.0), (4, 3, 0.05), (9, 1, 0.15)],
    )
    def test_one_free_per_key_phrase_then_5_percent_capped_at_15(
        self, hesitations, phrases, penalty
    ):
        assert HesitationFactor().penalty(hesitations, phrases) == pytest.approx(
            penalty
        )


class TestSelfCorrection:
    def test_it_hits_the_corrected_phrase_share_only(self):
        attempt = MatchResult(SELF_CORRECTED, attempts=2)

        assert SelfCorrectionFactor().penalty(attempt, 1) == 0.25
        assert round(SelfCorrectionFactor().penalty(attempt, 3), 4) == 0.0833

    def test_per_phrase_it_never_passes_the_set_penalty(self):
        attempt = MatchResult(SELF_CORRECTED, attempts=3)

        assert SelfCorrectionFactor(per_try=True).penalty(attempt, 1) == 0.25
        # Two wrong tries on one of three phrases: 43.75% ÷ 3.
        assert (
            round(SelfCorrectionFactor(per_try=True).penalty(attempt, 3), 4) == 0.1458
        )

    def test_a_fluent_answer_pays_nothing(self):
        assert SelfCorrectionFactor().penalty(MatchResult(FLUENT), 1) == 0.0
        assert SelfCorrectionFactor().penalty(None, 1) == 0.0
