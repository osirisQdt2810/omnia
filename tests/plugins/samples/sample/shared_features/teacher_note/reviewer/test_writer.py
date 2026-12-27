"""Who writes the notes: the card's own model, off the main thread, and never an exception."""

from __future__ import annotations

import json
import types

import pytest

from omnia.core.components import services
from omnia.core.system import anki_compat
from omnia.plugins.samples.sample import TeacherNoteFeature
from omnia.plugins.samples.sample.scope import FeatureScope
from omnia.plugins.samples.sample.shared_features.teacher_note.config import (
    TeacherNoteNoteType,
    TeacherNoteSettings,
)
from omnia.plugins.samples.sample.shared_features.teacher_note.reviewer.writer import (
    WRITER,
)

_ASKED = {"question": "Q?", "checks": ["Answers first"], "text": "Yes, I do."}
_REPLY = json.dumps(
    {
        "checks": [{"met": True, "quote": "Yes"}],
        "good": "Quick.",
        "fix": "",
        "better": "",
    }
)


class _Model:
    def __init__(self, reply: str = _REPLY) -> None:
        self.reply = reply
        self.prompts: list[str] = []

    def generate_text(self, prompt, *, system=None, temperature=None, max_tokens=None):
        assert temperature == 0 and system
        self.prompts.append(prompt)
        return self.reply


@pytest.fixture
def env(monkeypatch):
    space = types.SimpleNamespace(
        card=object(), card_name="Ask 1", model=_Model(), chosen=[], jobs=[]
    )

    def llm(**choice):
        space.chosen.append(tuple(choice.values()))
        if space.model is None:
            raise RuntimeError("no key")
        return space.model

    def run(op, *, on_success, on_failure, **kwargs):
        assert "label" not in kwargs and kwargs["uses_collection"] is False

        def finish():
            try:
                result = op()
            except Exception as exc:
                on_failure(exc)
            else:
                on_success(result)

        space.jobs.append(finish)

    monkeypatch.setattr(anki_compat, "run_in_background", run)
    monkeypatch.setattr(anki_compat, "card_note_type_name", lambda _c: "Speaking")
    monkeypatch.setattr(anki_compat, "card_template_name", lambda _c: space.card_name)
    entry = TeacherNoteNoteType(
        enabled=True,
        model="small",
        provider="p",
        cards={"Talk 2": {"model": "big", "provider": "p"}, "Exam": {"enabled": False}},
    )
    ctx = types.SimpleNamespace(providers=types.SimpleNamespace(llm=llm))
    feature = TeacherNoteFeature()
    feature.attach(ctx, FeatureScope(TeacherNoteSettings(), {"Speaking": entry}))
    space.writer = services.lookup(WRITER)
    yield space
    feature.detach(ctx)
    assert services.lookup(WRITER) is None


def _ask(env) -> list[dict]:
    told: list[dict] = []
    env.writer.ask(env.card, _ASKED, told.append)
    while env.jobs:
        env.jobs.pop(0)()
    return told


class TestWhichCards:
    @pytest.mark.parametrize(("card", "model"), [("Ask 1", "small"), ("Talk 2", "big")])
    def test_each_is_read_by_its_own_model(self, env, card, model):
        env.card_name = card

        assert env.writer.writes(env.card)
        assert env.chosen == [("p", model, "")]

    def test_not_one_switched_off_nor_another_note_types(self, env, monkeypatch):
        env.card_name = "Exam"
        assert not env.writer.writes(env.card)
        monkeypatch.setattr(anki_compat, "card_note_type_name", lambda _c: "Basic")
        env.card_name = "Ask 1"
        assert not env.writer.writes(env.card)

    def test_with_no_model_set_up_nothing_is_written(self, env):
        env.model = None

        assert not env.writer.writes(env.card)


class TestTheNote:
    def test_it_comes_back_once_off_the_main_thread(self, env):
        told: list[dict] = []
        env.writer.ask(env.card, _ASKED, told.append)
        assert told == [] and len(env.jobs) == 1

        env.jobs.pop()()

        assert told == [
            {"ticks": [True], "good": "Quick.", "fix": "", "better": "", "error": ""}
        ]
        assert "Yes, I do." in env.model.prompts[0]

    def test_a_reply_nobody_can_read_says_why(self, env):
        env.model.reply = "Lovely answer!"

        (said,) = _ask(env)

        assert "JSON" in said["error"] and "ticks" not in said


class TestHowItIsWritten:
    def test_the_cards_style_is_asked_for_and_kept_to(self, env, monkeypatch):
        entry = TeacherNoteNoteType(
            enabled=True, language="vi", cards={"Talk 2": {"fixes": "three"}}
        )
        env.writer._scope = FeatureScope(TeacherNoteSettings(), {"Speaking": entry})
        env.model.reply = json.dumps({**json.loads(_REPLY), "fix": ["One.", "Two."]})

        (one,), env.card_name = _ask(env), "Talk 2"
        (three,) = _ask(env)

        assert all("in Vietnamese" in prompt for prompt in env.model.prompts)
        assert one["fix"] == "One." and "more" not in one
        assert (three["fix"], three["more"]) == ("One.", ["Two."])
