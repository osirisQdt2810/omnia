"""A reported part answer, scored (:class:`PartScorer`)."""

from __future__ import annotations

import types

from omnia.plugins.samples.sample.interview_speaking.step_through.answer import (
    AnswerParts,
)
from omnia.plugins.samples.sample.interview_speaking.step_through.asking import (
    AskedPart,
    Choice,
)
from omnia.plugins.samples.sample.interview_speaking.step_through.flow import (
    PartReport,
    PartScorer,
)

PART = AnswerParts.of(
    "We cache the catalogue reads. || The catch is staleness at checkout.", "", "cache"
).parts[0]


class _Voice:
    """Voice Answer's spoken practice: its score of what was said."""

    def __init__(self, result=None, fails=False):
        self.calls = []
        self._result = result
        self._fails = fails

    def score(self, transcript, answer, key_phrases, latency_s=None):
        self.calls.append((transcript, answer, tuple(key_phrases), latency_s))
        if self._fails:
            raise RuntimeError("model gone")
        return self._result


def _report(kind, text="", option=-1, latency_s=None):
    return PartReport(7, 0, kind, text, option, latency_s)


class TestSaid:
    def test_voice_answers_score_of_the_part_by_its_key_phrases(self):
        voice = _Voice(
            {
                "score": 0.9,
                "phrases": [{"phrase": "cache", "covered": True}],
                "breakdown": "correct 100% × speed 0.90 = 90%",
            }
        )
        scorer = PartScorer(lambda: voice)

        score = scorer.score(
            PART, AskedPart("say"), _report("said", "we cache it", latency_s=2.0)
        )

        assert voice.calls == [("we cache it", PART.text, ("cache",), 2.0)]
        assert (score.kind, score.score, score.phrases) == (
            "said",
            0.9,
            (("cache", True),),
        )

    def test_nothing_to_grade_by_or_voice_off_falls_back_to_the_words_said(self):
        for voice in (_Voice(None), _Voice(fails=True), None):
            scorer = PartScorer(lambda v=voice: v)

            score = scorer.score(
                PART, AskedPart("say"), _report("said", "catalogue reads")
            )

            assert score.score == 2 / 3  # cache, catalogue, reads: two said

    def test_nothing_said_is_skipped(self):
        score = PartScorer().score(PART, AskedPart("say"), _report("said", ""))

        assert (score.kind, score.score) == ("skipped", 0.0)


class TestTypedPickedAndOwn:
    def test_typed_is_its_share_of_characters(self):
        score = PartScorer().score(
            PART, AskedPart("type"), _report("typed", "we cache the catalogue reads")
        )

        assert score.score == 1.0

    def test_a_pick_is_checked_against_the_choice_drawn(self):
        asked = AskedPart("choice", choice=Choice(("a", "b", "c", "d"), 2))

        right = PartScorer().score(PART, asked, _report("choice", option=2))
        wrong = PartScorer().score(PART, asked, _report("choice", option=0))
        nonsense = PartScorer().score(PART, asked, _report("choice", option=9))

        assert (right.score, right.heard) == (1.0, "c")
        assert (wrong.score, nonsense.kind) == (0.0, "skipped")

    def test_answered_to_oneself_is_not_scored(self):
        score = PartScorer().score(PART, AskedPart("say"), _report("self"))

        assert score.score is None


def test_the_voice_is_found_each_time():
    found = types.SimpleNamespace(voice=None)
    scorer = PartScorer(lambda: found.voice)
    found.voice = _Voice({"score": 0.5, "phrases": [], "breakdown": ""})

    assert scorer.score(PART, AskedPart("say"), _report("said", "x")).score == 0.5
