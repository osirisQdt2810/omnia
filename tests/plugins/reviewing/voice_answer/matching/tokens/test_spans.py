"""Words written joined or apart: compounds pair across the join, end to end (pure).

The learner's report: "lobster pot" heard as "lobsterpot" scored 0, because "lobsterpot" scored
0.70 against "lobster" (under Word match) and "pot" paired with nothing. Here, at the learner's
Word match of 0.85, every way of writing a compound pairs with every other, a mishearing still
counts across the join, and nothing that did not pair before pairs now.
"""

from __future__ import annotations

import pytest

from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.matching.checker import AnswerChecker
from omnia.plugins.reviewing.voice_answer.matching.coverage import (
    CoverageReport,
    PhraseResult,
)
from omnia.plugins.reviewing.voice_answer.matching.reference import ModelAnswer
from omnia.plugins.reviewing.voice_answer.matching.score import SpokenAnswer
from omnia.plugins.reviewing.voice_answer.matching.score.correctness import Correctness
from omnia.plugins.reviewing.voice_answer.matching.strategies.strategy import FLUENT
from omnia.plugins.reviewing.voice_answer.matching.tokens import (
    FuzzyPhoneticScorer,
    SpanScorer,
)

#: The learner's Word match.
WORD_MATCH = 0.85


def _attempt(target: str, said: str):
    checker = AnswerChecker(
        VoiceAnswerSettings(word_match=WORD_MATCH),
        embedder=lambda: None,
        llm=lambda: None,
    )
    result = checker.attempt(said, ModelAnswer(target, ()), "en")
    assert result is not None
    return result


#: Each way a compound is written, heard for each other way.
_COMPOUNDS = [
    ("lobster pot", "lobsterpot"),
    ("lobster pot", "lobster-pot"),
    ("lobsterpot", "lobster pot"),
    ("lobsterpot", "lobster-pot"),
    ("ice cream", "icecream"),
    ("icecream", "ice cream"),
    ("pom-pom", "pom pom"),
    ("pom-pom", "pompom"),
    ("pom pom", "pom-pom"),
    ("pompom", "pom-pom"),
    ("pompom", "pom pom"),
    ("well-known", "well known"),
    ("well known", "well-known"),
    ("e-mail", "email"),
    ("email", "e-mail"),
]


class TestACompoundHeardJoinedOrApart:
    @pytest.mark.parametrize(("target", "said"), _COMPOUNDS)
    def test_it_is_said_in_full(self, target, said):
        result = _attempt(target, said)

        assert (result.verdict, result.score, result.coverage) == (FLUENT, 1.0, 1.0)

    @pytest.mark.parametrize(
        ("target", "said"),
        [("lobsterpot", "loster pot"), ("lobster pot", "losterpot")],
    )
    def test_a_mishearing_across_the_join_still_counts(self, target, said):
        result = _attempt(target, said)

        assert result.verdict == FLUENT
        assert round(result.score, 2) == 0.9

    def test_the_words_it_was_heard_as_are_kept(self):
        assert _attempt("lobsterpot", "um lobster pot").kept == (0, 1)
        assert _attempt("lobster pot", "lobsterpot").kept == (0,)


class TestNoFalsePairs:
    def test_a_join_too_far_off_stays_unpaired(self):
        # "pompon" against "pompom" is 0.83: under the learner's 0.85.
        assert not _attempt("pom-pom", "pom pon").accepted

    def test_a_near_word_stays_unpaired(self):
        assert not _attempt("pounce", "pounds").accepted

    def test_a_word_said_alone_does_not_cover_the_short_word_after_it(self):
        # "customer" is "customer on" with "on" left out, not the two written together.
        spans = SpanScorer(FuzzyPhoneticScorer("en"))

        assert spans.score(("customer", "on"), ("customer",)) == 0.0

    def test_numbers_are_never_joined(self):
        spans = SpanScorer(FuzzyPhoneticScorer("en"))

        assert spans.score(("25",), ("2", "5")) == 0.0

    def test_a_phrase_said_exactly_pairs_word_by_word(self):
        result = _attempt("ice cream cone", "ice cream cone")

        assert (result.verdict, result.score, result.kept) == (FLUENT, 1.0, (0, 1, 2))


class TestAKeyPhrase:
    @pytest.mark.parametrize(
        ("phrase", "said"),
        [
            ("lobster pot", "I put it in the lobsterpot"),
            ("lobsterpot", "the lobster pot"),
            ("pom-pom", "a red pom pom"),
            ("ice cream", "icecream please"),
        ],
    )
    def test_its_words_joined_or_apart_score_in_full(self, phrase, said):
        report = CoverageReport(phrases=(PhraseResult(phrase, False, 0.0),))

        scores = Correctness(word_match=WORD_MATCH).phrase_scores(
            report, SpokenAnswer(said, "en")
        )

        assert scores == (1.0,)

    def test_a_mishearing_across_the_join_earns_its_similarity(self):
        report = CoverageReport(phrases=(PhraseResult("lobster pot", False, 0.0),))

        (score,) = Correctness(word_match=WORD_MATCH).phrase_scores(
            report, SpokenAnswer("losterpot", "en")
        )

        assert round(score, 2) == 0.9
