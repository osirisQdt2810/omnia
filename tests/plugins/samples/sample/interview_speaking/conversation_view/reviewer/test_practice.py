"""The practice run's handlers on Voice Answer's spoken practice, and Auto Flip held."""

from __future__ import annotations

import json
import types

import pytest

from omnia.core.components import services
from omnia.core.system import anki_compat
from omnia.plugins.samples.sample.interview_speaking.conversation_view.reviewer.practice import (
    AUTO_FLIP,
    VOICE,
    PracticeRun,
)
from omnia.plugins.samples.sample.interview_speaking.conversation_view.spec import (
    ThreadSpec,
)

_NOTE = ThreadSpec().read(
    7, ["thread::a"], {"Answer": "Use a queue.", "KeyPhrases": "queue || retries"}
)


class _Voice:
    def __init__(self) -> None:
        self.calls: list = []

    def listen(self, report):
        self.calls.append("listen")
        report(
            {"phase": "listening", "text": "", "done": False, "error": "", "note": ""}
        )

    def stop(self):
        self.calls.append("stop")

    def cancel(self):
        self.calls.append("cancel")

    def check(self, heard, answer, phrases):
        self.calls.append(("check", heard, answer, tuple(phrases)))
        return [{"phrase": p, "covered": p in heard} for p in phrases]


class _AutoFlip:
    def __init__(self) -> None:
        self.calls: list = []

    def hold_question(self, card_id):
        self.calls.append(("hold_question", card_id))

    def release_answer(self, card_id):
        self.calls.append(("release_answer", card_id))


@pytest.fixture
def page(monkeypatch):
    evals: list[str] = []
    monkeypatch.setattr(anki_compat, "reviewer_eval", evals.append)
    monkeypatch.setattr(
        anki_compat, "current_card", lambda: types.SimpleNamespace(id=70)
    )
    monkeypatch.setattr(anki_compat, "reviewer_side", lambda: "question")
    return evals


@pytest.fixture
def voice():
    found = _Voice()
    services.provide(VOICE, found)
    yield found
    services.revoke(VOICE)


def _run() -> PracticeRun:
    return PracticeRun(lambda nid: _NOTE if nid == 7 else None)


class TestWithVoiceAnswer:
    def test_listen_holds_auto_flip_and_pushes_each_update(self, page, voice):
        flip = _AutoFlip()
        services.provide(AUTO_FLIP, flip)
        try:
            reply = _run().on_listen({}, None)
        finally:
            services.revoke(AUTO_FLIP)

        assert reply == {"voice": True}
        assert flip.calls == [("hold_question", 70)]
        (pushed,) = page
        assert pushed.startswith(
            "window.omniaThreadView && window.omniaThreadView.heard("
        )
        assert json.loads(pushed[pushed.index("(") + 1 : pushed.rindex(")")])[
            "phase"
        ] == ("listening")

    def test_check_reads_the_steps_note_and_asks_voice_answer(self, page, voice):
        reply = _run().on_check({"note": 7, "text": "a queue", "startMs": 6000}, None)

        assert voice.calls == [
            ("check", "a queue", "Use a queue.", ("queue", "retries"))
        ]
        assert reply["ok"] is True
        assert (reply["covered"], reply["missed"], reply["slow"]) == (
            ["queue"],
            ["retries"],
            True,
        )

    def test_stop_and_cancel_reach_voice_answer(self, page, voice):
        run = _run()
        run.on_stop({}, None)
        run.on_cancel({}, None)
        assert voice.calls == ["stop", "cancel"]
        assert PracticeRun.available()


class TestWithoutVoiceAnswer:
    def test_listen_says_so_and_the_ticks_are_read(self, page):
        run = _run()
        assert run.on_listen({}, None) == {"voice": False}
        assert not PracticeRun.available()

        reply = run.on_check({"note": 7, "ticks": ["retries", 3], "startMs": 0}, None)

        assert (reply["covered"], reply["missed"]) == (["retries"], ["queue"])

    def test_a_bad_note_id_is_refused(self, page):
        run = _run()
        assert run.on_check({"note": "7"}, None) == {"ok": False}
        assert run.on_check({"note": True}, None) == {"ok": False}
        assert run.on_check({"note": 99}, None) == {"ok": False}
