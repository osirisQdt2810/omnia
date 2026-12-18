"""The seam: a card's owner declares, a voice publishes, the page gets an event."""

from __future__ import annotations

import json
import logging
import types

import pytest

from omnia.core.reviewer.voice_input.expectation import (
    CHOICE,
    ORDER,
    TEXT,
    Expectation,
    Resolution,
)
from omnia.core.reviewer.voice_input.seam import EVENT, NAMESPACE, VoiceInput
from omnia.core.reviewer.web_injector import WebInjector
from omnia.core.system import anki_compat

OPTIONS = ["Paris", "Rome", "Madrid"]


@pytest.fixture
def seam(monkeypatch, gui_hooks):
    reviewer = types.SimpleNamespace(card=types.SimpleNamespace(id=7))
    evals: list[str] = []
    monkeypatch.setattr(
        anki_compat, "main_window", lambda: types.SimpleNamespace(reviewer=reviewer)
    )
    monkeypatch.setattr(anki_compat, "current_card", lambda: reviewer.card)
    monkeypatch.setattr(anki_compat, "reviewer_eval", evals.append)
    web = WebInjector()
    voice = VoiceInput(web)
    voice.install()
    space = types.SimpleNamespace(
        voice=voice, web=web, reviewer=reviewer, evals=evals, hooks=gui_hooks
    )
    yield space
    voice.uninstall()


def _declare(seam, payload, context=None):
    message = "omnia:" + json.dumps(
        {"plugin": NAMESPACE, "op": "expect", "data": payload}
    )
    return seam.web._router.dispatch(message, context or seam.reviewer)[1]


def _detail(js: str) -> dict:
    return json.loads(js.rsplit("})(", 1)[1].rstrip(");"))


class TestTheOwnerDeclares:
    def test_from_python(self, seam):
        seam.voice.expect(7, Expectation(CHOICE, tuple(OPTIONS)))

        assert seam.voice.expected(7) == Expectation(CHOICE, tuple(OPTIONS))

    def test_from_the_page_of_the_live_reviewer(self, seam):
        reply = _declare(seam, {"kind": "choice", "options": OPTIONS})

        assert reply == {"ok": True}
        assert seam.voice.expected(7).options == tuple(OPTIONS)

    def test_another_webview_is_refused(self, seam):
        reply = _declare(seam, {"kind": "choice", "options": OPTIONS}, context=object())

        assert reply["ok"] is False and seam.voice.expected(7) is None

    def test_a_late_declaration_for_another_card_is_refused(self, seam):
        reply = _declare(seam, {"kind": "number", "card_id": 6})

        assert reply["ok"] is False and seam.voice.expected(7) is None

    def test_an_unusable_declaration_says_why(self, seam):
        reply = _declare(seam, {"kind": "essay"})

        assert reply["ok"] is False and "essay" in reply["error"]


class TestTheVoicePublishes:
    def test_the_page_gets_the_words_and_how_they_read(self, seam):
        seam.voice.expect(7, Expectation(CHOICE, tuple(OPTIONS)))

        resolution = seam.voice.publish(7, "Rome", language="en")

        assert resolution.index == 1
        (js,) = seam.evals
        assert f"new CustomEvent({json.dumps(EVENT)}" in js
        assert _detail(js) == {
            "card_id": 7,
            "text": "Rome",
            "final": True,
            "kind": "choice",
            "understood": True,
            "dont_know": False,
            "index": 1,
            "sequence": [],
            "value": None,
            "partial": False,
            "again": False,
            "answer": "Rome",
        }

    def test_the_latency_rides_along_when_measured(self, seam):
        seam.voice.expect(7, Expectation(TEXT, until=("next",)))

        seam.voice.publish(7, "the cache warms up next", latency_s=1.23456)

        detail = _detail(seam.evals[0])
        assert detail["latency_s"] == 1.235
        assert (detail["understood"], detail["answer"]) == (True, "the cache warms up")

    def test_a_card_that_declared_nothing_still_gets_the_words(self, seam):
        resolution = seam.voice.publish(7, "hello")

        assert resolution is None
        assert _detail(seam.evals[0]) == {"card_id": 7, "text": "hello", "final": True}

    def test_what_was_heard_and_how_it_read_is_logged(self, seam, caplog):
        seam.voice.expect(7, Expectation(CHOICE, tuple(OPTIONS)))

        with caplog.at_level(logging.INFO):
            seam.voice.publish(7, "banana", language="en")
            seam.voice.publish(8, "hello")

        assert (
            "card 7 heard 'banana' (en) -> choice of 3: not understood" in caplog.text
        )
        assert (
            "card 8 heard 'hello' (any language) -> no answer declared" in caplog.text
        )

    @pytest.mark.parametrize(
        "resolution, outcome",
        [
            (Resolution(CHOICE, "b", True, index=1), "choice of 3: index 1"),
            (Resolution(CHOICE, "", True, dont_know=True), "choice of 3: I don't know"),
            (
                Resolution(ORDER, "c a b", True, sequence=(2, 0, 1)),
                "sequence [2, 0, 1]",
            ),
            (Resolution("number", "42", True, value=42.0), "number: value 42"),
            (Resolution("text", "hi", True), "text: understood"),
        ],
    )
    def test_each_outcome_reads_in_a_few_words(self, resolution, outcome):
        expectation = Expectation(
            resolution.kind,
            tuple(OPTIONS) if resolution.kind in (CHOICE, ORDER) else (),
        )

        assert outcome in VoiceInput.outcome(expectation, resolution)

    def test_words_are_passed_as_json_never_as_script(self, seam):
        said = '"); alert(1); ("'

        seam.voice.publish(7, said)

        assert _detail(seam.evals[0])["text"] == said


class TestForgetting:
    def test_a_new_question_forgets_other_cards_but_not_its_own(self, seam):
        seam.voice.expect(6, Expectation("number"))
        seam.voice.expect(7, Expectation("number"))

        seam.hooks.reviewer_did_show_question.fire(types.SimpleNamespace(id=7))

        assert seam.voice.expected(6) is None and seam.voice.expected(7) is not None

    def test_the_answer_side_forgets_everything(self, seam):
        seam.voice.expect(7, Expectation("number"))

        seam.hooks.reviewer_did_show_answer.fire(types.SimpleNamespace(id=7))

        assert seam.voice.expected(7) is None

    def test_uninstall_leaves_nothing(self, seam):
        seam.voice.uninstall()

        assert not seam.web._router._handlers
        assert seam.hooks.reviewer_did_show_question.count() == 0
        seam.voice.install()  # the fixture uninstalls again
