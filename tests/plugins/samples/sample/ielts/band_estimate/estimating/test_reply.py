"""The model's reply read: bands checked, the overall rounded, invented faults dropped."""

from __future__ import annotations

import json

import pytest

from omnia.core.intelligence.providers.llm import ReplyError
from omnia.plugins.samples.sample.ielts.band_estimate.estimating.answer import (
    ExamAnswer,
)
from omnia.plugins.samples.sample.ielts.band_estimate.estimating.criteria import (
    CriteriaSet,
)
from omnia.plugins.samples.sample.ielts.band_estimate.estimating.reply import (
    BandEstimate,
)

_TASK_2 = CriteriaSet.writing(2, False)
_ANSWER = ExamAnswer("The town's parks is free, and people loves them.", "", "", "", 0)


def _reply(bands=(6, 6, 6, 6), faults=()) -> str:
    keys = ("task", "cc", "lr", "gra")
    criteria = {
        k: {"band": b, "reason": f"why {k}"} for k, b in zip(keys, bands, strict=False)
    }
    return json.dumps({"criteria": criteria, "faults": list(faults)})


def _parse(reply: str) -> BandEstimate:
    return BandEstimate.parse(reply, _TASK_2, _ANSWER)


def _fault(quote: str) -> dict:
    return {"quote": quote, "better": "better", "why": "why"}


class TestReadingAReply:
    def test_the_bands_and_reasons_by_criterion(self):
        found = _parse(_reply((7, 6, 6, 5)))
        assert found.payload() == {
            "overall": "6.0",
            "bands": {"task": 7, "cc": 6, "lr": 6, "gra": 5},
            "reasons": {k: f"why {k}" for k in ("task", "cc", "lr", "gra")},
            "faults": [],
        }

    @pytest.mark.parametrize("wrap", ["```json\n{}\n```", "Here it is:\n{}\nDone."])
    def test_a_fence_or_a_sentence_around_it_is_fine(self, wrap):
        assert _parse(wrap.replace("{}", _reply())).overall == 6

    @pytest.mark.parametrize("reply", ["", "I cannot.", "[1]", "{broken}", "} {"])
    def test_no_json_is_an_error(self, reply):
        with pytest.raises(ReplyError, match="JSON"):
            _parse(reply)

    @pytest.mark.parametrize("band", [None, 10, -1, "good", True, float("nan")])
    def test_a_band_that_is_not_one_is_an_error_naming_its_criterion(self, band):
        with pytest.raises(ReplyError, match="Lexical Resource"):
            _parse(_reply((6, 6, band, 6)))

    def test_a_missing_criterion_is_an_error(self):
        with pytest.raises(ReplyError):
            _parse('{"criteria": {"task": {"band": 6}}}')

    def test_braces_before_the_object_are_passed_over(self):
        thought = 'First {weigh it}, then {"a": 1}. '
        assert _parse(thought + _reply()).bands

    def test_a_band_in_quotes_reads_and_a_half_goes_down(self):
        assert _parse(_reply(("7", 6.5, 6, 6))).bands["task"] == 7
        assert _parse(_reply(("7", 6.5, 6, 6))).bands["cc"] == 6


class TestOverall:
    @pytest.mark.parametrize(
        ("bands", "overall"),
        [
            ((6, 6, 6, 7), 6.5),
            ((6, 6, 7, 7), 6.5),
            ((6, 7, 7, 7), 7.0),
            ((0, 0, 0, 0), 0.0),
            ((9, 9, 9, 9), 9.0),
        ],
    )
    def test_the_mean_to_the_nearest_half_a_quarter_going_up(self, bands, overall):
        assert _parse(_reply(bands)).overall == overall

    def test_three_criteria_average_over_three(self):
        reply = json.dumps(
            {"criteria": {"fc": {"band": 6}, "lr": {"band": 6}, "gra": {"band": 7}}}
        )
        found = BandEstimate.parse(reply, CriteriaSet.speaking(), _ANSWER)
        assert found.overall == 6.5


class TestFaults:
    def test_only_the_learners_own_words_are_quoted(self):
        found = _parse(
            _reply(faults=[_fault("Parks IS  free"), _fault("cars are bad")])
        )
        assert [f.quote for f in found.faults] == ["Parks IS free"]

    def test_quote_marks_do_not_hide_a_quote(self):
        assert _parse(_reply(faults=[_fault("“The town’s parks”")])).faults

    def test_at_most_three_and_nothing_malformed(self):
        faults = ["odd", {}, {"quote": "free"}, *[_fault("people loves")] * 5]
        assert len(_parse(_reply(faults=faults)).faults) == 3

    def test_faults_that_are_not_a_list_are_none(self):
        reply = json.loads(_reply())
        reply["faults"] = "none"
        assert _parse(json.dumps(reply)).faults == ()
