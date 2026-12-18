"""``feedback/fit/scoring``: each transcript of a take weighed once, off the Qt thread."""

from __future__ import annotations

import math

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.plugins.reviewing.voice_answer.feedback.fit import FitAnswer, FitScoring


class _Scorer:
    def __init__(self, ratio: float = 0.63, error: Exception | None = None) -> None:
        self.ratio, self.error = ratio, error
        self.calls: list[tuple[bytes, list[str], str]] = []

    def __call__(self, audio, candidates, language):
        self.calls.append((audio, list(candidates), language))
        if self.error is not None:
            raise self.error
        return [0.0] + [math.log(self.ratio)] * (len(candidates) - 1)


class _Async:
    """Runs inline unless ``defer``; keeps what it was asked to run."""

    def __init__(self) -> None:
        self.defer = False
        self.pending: list = []

    def __call__(self, op, on_success, on_failure, label=None):
        if self.defer:
            self.pending.append((op, on_success, on_failure))
            return
        self.run(op, on_success, on_failure)

    @staticmethod
    def run(op, on_success, on_failure):
        try:
            result = op()
        except Exception as exc:
            on_failure(exc)
            return
        on_success(result)


ANSWER = FitAnswer("pounce", (), "en")


def _scoring(scorer=None, run=None) -> tuple[FitScoring, _Async]:
    run = run or _Async()
    return FitScoring(scorer, run, b"RIFF-take"), run


class TestWeighing:
    def test_a_transcript_is_weighed_once_with_the_take_and_its_language(self):
        scorer = _Scorer()
        scoring, _run = _scoring(scorer)
        done: list[str] = []
        scoring.weigh(ANSWER, "Pounds.", lambda: done.append("x"))
        scoring.weigh(ANSWER, "Pounds.", lambda: done.append("again"))
        assert scorer.calls == [(b"RIFF-take", ["Pounds.", "Pounce."], "en")]
        assert done == ["x"]
        (meter,) = scoring.block(ANSWER, "Pounds.")["meters"]
        assert (meter["percent"], meter["band"]) == (63, "close")

    def test_while_on_its_way_the_card_says_so(self):
        run = _Async()
        run.defer = True
        scoring, _ = _scoring(_Scorer(), run)
        scoring.weigh(ANSWER, "Pounds.", lambda: None)
        assert scoring.block(ANSWER, "Pounds.")["status"]
        # Not asked yet: the same line (it is asked as soon as the take is heard).
        assert scoring.block(ANSWER, "Bounce.")["status"]

    def test_a_transcript_that_says_the_answer_is_never_sent(self):
        scorer = _Scorer()
        scoring, _ = _scoring(scorer)
        scoring.weigh(ANSWER, "Pounce.", lambda: None)
        assert scorer.calls == []
        assert scoring.block(ANSWER, "Pounce.")["meters"][0]["band"] == "right"

    def test_a_failure_is_the_cards_line(self):
        scoring, _ = _scoring(_Scorer(error=ProviderError("server down")))
        scoring.weigh(ANSWER, "Pounds.", lambda: None)
        assert "server down" in scoring.block(ANSWER, "Pounds.")["error"]


class TestNothingToWeigh:
    def test_no_scoring_model_says_where_to_choose_one(self):
        scoring, _ = _scoring(None)
        scoring.weigh(ANSWER, "Pounds.", lambda: None)
        assert "Scoring model" in scoring.block(ANSWER, "Pounds.")["hint"]

    def test_no_answer_or_nothing_heard_has_no_block(self):
        scoring, _ = _scoring(_Scorer())
        assert scoring.block(FitAnswer(""), "Pounds.") is None
        assert scoring.block(ANSWER, "  ") is None

    def test_key_phrases_and_several_answers_reach_the_targets(self):
        answer = FitAnswer(
            "one\nI wake up at seven and have breakfast.", ("have breakfast",)
        )
        targets = answer.targets("I wake up at seven and eat breakfast.")
        assert "I wake up at seven and have breakfast." in targets.texts
