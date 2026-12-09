"""The test panel: one sentence through the clippers' service, off the main thread."""

from __future__ import annotations

import json

from omnia.core.intelligence.providers.presets import AIChoice
from omnia.core.language.i18n import Text
from omnia.gui.intelligence.phrase_check.playground import Playground
from omnia.plugins.intelligence.phrase_check import CHECK_SERVICE
from omnia.plugins.intelligence.phrase_check.checking.checker import PhraseCheckError
from omnia.plugins.intelligence.phrase_check.wording.correction import parse
from omnia.plugins.intelligence.phrase_check.wording.payload import as_payload


class _Runner:
    """Runs the background work at once, recording how it was asked to run."""

    def __init__(self):
        self.asked: list = []

    def __call__(self, op, *, on_success, on_failure, **kwargs):
        self.asked.append(kwargs)
        try:
            result = op()
        except Exception as exc:
            on_failure(exc)
        else:
            on_success(result)


_DEFAULT_MODEL = (AIChoice(), {"provider": "acme", "model": "m1"})


def _playground(check, model=_DEFAULT_MODEL):
    pushed: list = []
    runner = _Runner()
    services = {CHECK_SERVICE: check} if check else {}
    panel = Playground(pushed.append, lambda: model, lookup=services.get, runner=runner)
    return panel, pushed, runner


def _answer(pushed):
    script = pushed[-1]
    start = script.index("checked(") + len("checked(")
    token, answer = json.loads("[" + script[start : script.rindex(")")] + "]")
    return token, answer


class TestTheRoundTrip:
    def test_the_clippers_payload_comes_back_with_its_token(self):
        def check(text):
            return as_payload(parse({"rewritten": "I agree."}, original=text))

        panel, pushed, runner = _playground(check)

        started = panel.run({"text": "I am agree.", "token": 42})

        assert started["started"] is True
        assert runner.asked[0]["uses_collection"] is False
        token, answer = _answer(pushed)
        assert token == 42
        assert answer["result"]["rewritten"] == "I agree."
        assert answer["result"]["highlight"]

    def test_a_failure_written_for_a_person_is_shown_as_it_is(self):
        def check(text):
            raise PhraseCheckError(Text("That is too long.", "Quá dài."))

        panel, pushed, _ = _playground(check)
        panel.run({"text": "x", "token": 1})

        assert _answer(pushed)[1] == {"error": "That is too long."}

    def test_any_other_failure_points_at_the_log(self):
        def check(text):
            raise KeyError("internal")

        panel, pushed, _ = _playground(check)
        panel.run({"text": "x", "token": 1})

        assert "Omnia log" in _answer(pushed)[1]["error"]


class TestNothingToRun:
    def test_an_empty_box_is_said_at_once(self):
        panel, pushed, runner = _playground(lambda text: {})

        assert "Type a sentence" in panel.run({"text": "  "})["error"]
        assert runner.asked == [] and pushed == []

    def test_phrase_check_off_says_turn_it_on(self):
        panel, _, _ = _playground(None)

        assert "turn it on" in panel.run({"text": "x"})["error"]


class TestTheModelLabel:
    def test_omnia_s_default_names_the_default_model(self):
        panel, _, _ = _playground(None)

        assert panel.model_label() == "Omnia’s default — acme · m1"

    def test_a_chosen_model_is_named(self):
        panel, _, _ = _playground(None, model=(AIChoice("gemini_vertex", "flash"), {}))

        assert panel.model_label() == "Gemini (Vertex) · flash"
