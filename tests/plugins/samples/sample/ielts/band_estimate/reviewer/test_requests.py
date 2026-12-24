"""Asking for an estimate: one request per answer, errors kept, late results dropped."""

from __future__ import annotations

import json

import pytest

from omnia.core.system import anki_compat
from omnia.plugins.samples.sample.ielts.band_estimate.estimating.answer import (
    ExamAnswer,
)
from omnia.plugins.samples.sample.ielts.band_estimate.estimating.criteria import (
    CriteriaSet,
)
from omnia.plugins.samples.sample.ielts.band_estimate.reviewer.requests import (
    EstimateRequests,
)

_CRITERIA = CriteriaSet.writing(2, False)
_ANSWER = ExamAnswer("An answer.", "Q", "", "", 0)
_REPLY = json.dumps({"criteria": {k: {"band": 6} for k in ("task", "cc", "lr", "gra")}})


class _Model:
    def __init__(self, reply: str = _REPLY) -> None:
        self.reply = reply
        self.asked: list[dict] = []

    def generate_text(self, prompt, *, system=None, temperature=None, max_tokens=None):
        self.asked.append(
            {"prompt": prompt, "system": system, "temperature": temperature}
        )
        return self.reply


@pytest.fixture
def jobs(monkeypatch):
    """What was sent to the background, run when the test says so."""
    waiting: list = []

    def run(op, *, on_success, on_failure, **kwargs):
        assert "label" not in kwargs  # a progress window would cover the card
        assert kwargs["uses_collection"] is False

        def finish():
            try:
                result = op()
            except Exception as exc:
                on_failure(exc)
            else:
                on_success(result)

        waiting.append(finish)

    monkeypatch.setattr(anki_compat, "run_in_background", run)
    return waiting


class TestOneRequestPerAnswer:
    def test_the_result_is_kept_and_shown(self, jobs):
        model, shown = _Model(), []
        requests = EstimateRequests(lambda: model, shown.append)

        requests.start(1, _CRITERIA, _ANSWER)
        assert requests.running(1, _ANSWER) and shown == []
        jobs.pop()()

        assert shown == [1] and not requests.running(1, _ANSWER)
        assert requests.finished(1, _ANSWER).overall == 6
        assert model.asked[0]["temperature"] == 0
        assert "An answer." in model.asked[0]["prompt"]

    def test_asking_again_sends_nothing_while_it_runs_or_once_it_is_there(self, jobs):
        requests = EstimateRequests(_Model, lambda _id: None)
        requests.start(1, _CRITERIA, _ANSWER)
        requests.start(1, _CRITERIA, _ANSWER)
        assert len(jobs) == 1
        jobs.pop()()
        requests.start(1, _CRITERIA, _ANSWER)
        assert jobs == []


class TestErrors:
    def test_a_reply_that_cannot_be_read_is_kept_until_asked_again(self, jobs):
        model = _Model("no idea")
        requests = EstimateRequests(lambda: model, lambda _id: None)
        requests.start(1, _CRITERIA, _ANSWER)
        jobs.pop()()
        assert "JSON" in requests.error(1, _ANSWER)

        model.reply = _REPLY
        requests.start(1, _CRITERIA, _ANSWER)
        assert requests.error(1, _ANSWER) == ""
        jobs.pop()()
        assert requests.finished(1, _ANSWER) is not None

    def test_a_provider_that_cannot_be_built_is_an_error_not_a_crash(self, jobs):
        def missing():
            raise RuntimeError("no key")

        shown: list[int] = []
        requests = EstimateRequests(missing, shown.append)
        requests.start(1, _CRITERIA, _ANSWER)
        assert jobs == [] and shown == [1]
        assert requests.error(1, _ANSWER) == "no key"


class TestForgetting:
    def test_a_late_result_is_dropped(self, jobs):
        shown: list[int] = []
        requests = EstimateRequests(_Model, shown.append)
        requests.start(1, _CRITERIA, _ANSWER)
        requests.forget()
        jobs.pop()()
        assert shown == [] and requests.finished(1, _ANSWER) is None
