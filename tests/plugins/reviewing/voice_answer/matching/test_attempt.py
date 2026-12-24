"""The strategy's verdict on a short answer, from a card and a transcript (pure)."""

from __future__ import annotations

import pytest

from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.matching.checker import AnswerChecker
from omnia.plugins.reviewing.voice_answer.matching.reference import ModelAnswer
from omnia.plugins.reviewing.voice_answer.matching.strategies import (
    AMBIGUOUS,
    FAIL,
    FLUENT,
    SELF_CORRECTED,
)


def _checker(**settings) -> AnswerChecker:
    return AnswerChecker(
        VoiceAnswerSettings(**settings), embedder=lambda: None, llm=lambda: None
    )


def _judge(transcript: str, answer: str, language: str = "", **settings):
    return _checker(**settings).attempt(transcript, ModelAnswer(answer), language)


class TestDisfluencies:
    @pytest.mark.parametrize(
        ("transcript", "answer", "verdict"),
        [
            # X1, X2, X, X3: wrong tries, then the right one.
            ("Robust? Strong… resilient, tough.", "resilient", SELF_CORRECTED),
            # A fluent first try, with fillers around it.
            ("Uh, um… resilient.", "resilient", FLUENT),
            ("The answer is resilient.", "resilient", FLUENT),
            # A sentence with a false start and a restart.
            (
                "The cat, the cat sat on the mat.",
                "The cat sat on the mat.",
                SELF_CORRECTED,
            ),
            (
                "The cat, sorry, the cat sat on the mat.",
                "The cat sat on the mat.",
                SELF_CORRECTED,
            ),
            # Fillers and a stutter inside a sentence.
            ("Uh the the cat, um, sat on the mat", "The cat sat on the mat.", FLUENT),
            # An ASR near-miss, by spelling and sound.
            ("We acommodate it", "We accommodate it", FLUENT),
            # Over-long spraying.
            ("cat dog bird fish resilient", "resilient", AMBIGUOUS),
            ("Nothing to do with it", "resilient", FAIL),
        ],
    )
    def test_the_verdict(self, transcript, answer, verdict):
        assert _judge(transcript, answer).verdict == verdict

    def test_a_competing_answer_said_is_a_guess(self):
        result = _checker().attempt(
            "sad, happy", ModelAnswer("happy"), competitors=["sad"]
        )

        assert result is not None and result.verdict == AMBIGUOUS

    @pytest.mark.parametrize(
        ("transcript", "answer"),
        [
            ("I do not know", "I don't know"),
            ("twenty-one", "21"),
            ("I'm sorry", "I am sorry"),  # the target's own cue word is no repair
        ],
    )
    def test_the_answer_is_cleaned_like_the_transcript(self, transcript, answer):
        assert _judge(transcript, answer).verdict == FLUENT


class TestTheTarget:
    def test_a_long_answer_is_no_single_target(self):
        long = " ".join(f"word{n}" for n in range(16))

        assert _judge("word1", long) is None

    def test_an_answer_on_several_lines_is_no_single_target(self):
        assert _judge("pay off", "pay off\nin the long run") is None

    def test_nothing_said_or_nothing_to_compare_is_no_verdict(self):
        assert _judge("", "resilient") is None
        assert _judge("resilient", "") is None

    def test_an_unspaced_language_is_no_verdict(self):
        assert _judge("こんにちは", "こんにちは", "ja") is None

    def test_another_form_fails_when_the_card_counts_only_the_word(self):
        answer = ModelAnswer("resilience", stem=False)

        result = _checker().attempt("resilient", answer)

        assert result is not None and result.verdict == FAIL


class TestTheSettings:
    def test_the_exact_strategy_can_be_chosen(self):
        result = _judge("robust resilient", "resilient", match_strategy="exact")

        assert (result.verdict, result.strategy) == (FAIL, "exact")

    def test_an_unknown_strategy_reads_as_tolerant(self):
        assert _judge("resilient", "resilient", match_strategy="newer").strategy == (
            "tolerant"
        )

    def test_the_tolerance_comes_from_the_settings(self):
        result = _judge("cat dog resilient", "resilient", max_attempts=2)

        assert result.verdict == AMBIGUOUS


class TestTier1CarriesIt:
    def test_the_first_report_holds_the_verdict(self):
        answer = ModelAnswer("resilient", ("resilient",))

        report = _checker().first("robust, resilient", answer)

        assert report is not None and report.attempt is not None
        assert report.attempt.verdict == SELF_CORRECTED
        assert report.payload()["attempt"]["note"] == "Self-corrected (2 tries)"

    def test_a_long_answer_reports_no_verdict(self):
        answer = ModelAnswer(" ".join(f"word{n}" for n in range(16)), ("word1",))

        report = _checker().first("word1", answer)

        assert report is not None and report.attempt is None
        assert report.payload()["attempt"] is None


class TestSelfCorrectionRules:
    """TODO 36's cases, through the real cleaner and strategy (target "shopping cart")."""

    @pytest.mark.parametrize(
        ("transcript", "answer", "verdict"),
        [
            # A wrong try and a bare "no" before the answer is a correction.
            ("trolley, no, shopping cart", "shopping cart", SELF_CORRECTED),
            # A comma between a word and its restart keeps the restart.
            ("shopping, shopping cart", "shopping cart", SELF_CORRECTED),
            # A correct first try said again stays fluent.
            ("shopping cart shopping cart", "shopping cart", FLUENT),
            ("Shopping cart. Shopping cart.", "shopping cart", FLUENT),
            # A cue after a correct answer is no correction.
            ("the cat sat, sorry, the cat sat", "the cat sat", FLUENT),
            # A variant word put in is no correction; two unrelated "the"s are no restart.
            ("the big cat sat", "the cat sat", FLUENT),
            ("the weather is nice, the cat sat", "the cat sat", FLUENT),
        ],
    )
    def test_the_verdict(self, transcript, answer, verdict):
        assert _judge(transcript, answer, "en").verdict == verdict


class TestTheCleanedAnswer:
    """What is typed and shown: the best attempt of each answer word, in order."""

    def test_headstand_handstand_is_handstand_self_corrected(self):
        result = _judge("Headstand Handstand", "handstand", "en")

        assert (result.verdict, result.said, result.repairs) == (
            SELF_CORRECTED,
            "handstand",
            1,
        )

    def test_a_phrase_repair_keeps_the_second_try(self):
        result = _judge("the cat sa the cat sat", "the cat sat", "en")

        assert (result.verdict, result.said) == (SELF_CORRECTED, "the cat sat")

    def test_i_go_i_went_keeps_i_went(self):
        # A lone "I" opens no restart (TODO 36): "I go" is words before the answer.
        result = _judge("I go, I went", "I went", "en")

        assert (result.verdict, result.said) == (FLUENT, "i went")

    def test_a_fluent_answer_is_left_as_said(self):
        assert _judge("Handstand.", "handstand", "en").said == ""

    def test_more_tries_than_allowed_is_a_guess(self):
        result = _judge("headstand backstand bandstand handstand", "handstand", "en")

        assert result.verdict == AMBIGUOUS and result.said == ""

    def test_the_global_strategy_and_tries_decide(self):
        answer = ModelAnswer("handstand")

        exact = _checker(match_strategy="exact")
        tight = _checker(max_attempts=1)

        assert exact.attempt("headstand handstand", answer, "en").verdict == FAIL
        assert tight.attempt("headstand handstand", answer, "en").verdict == AMBIGUOUS


class TestTheWordMatchSetting:
    def test_headstand_is_not_handstand_at_0_80(self):
        assert _judge("headstand", "handstand", "en").verdict == FAIL

    def test_headstand_is_handstand_at_0_75(self):
        assert _judge("headstand", "handstand", "en", word_match=0.75).verdict == FLUENT


class TestTheGuidesBigExample:
    def test_the_cat_sat_on_the_mat_with_a_restart_and_an_extra_word(self):
        result = _judge(
            "um, the cat sa- the cat sat on a the mat", "the cat sat on the mat", "en"
        )

        assert (result.verdict, result.coverage, result.said) == (
            SELF_CORRECTED,
            1.0,
            "the cat sat on the mat",
        )

    def test_a_missing_word_is_not_said(self):
        assert (
            _judge("the cat on the mat", "the cat sat on the mat", "en").verdict == FAIL
        )
