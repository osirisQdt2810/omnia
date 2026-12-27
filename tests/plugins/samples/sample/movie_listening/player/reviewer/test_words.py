"""A click on a word of a line: the learner's card, a model off the main thread, or why not."""

from __future__ import annotations

import types

import pytest

from omnia.core.components import services
from omnia.core.system import anki_compat
from omnia.plugins.general.word_lookup import LOOKUP_CAPABILITY
from omnia.plugins.samples.sample.movie_listening.player.config import (
    ScenePlayerNoteType,
    ScenePlayerSettings,
)
from omnia.plugins.samples.sample.movie_listening.player.reviewer.words import (
    LOOKUP,
    NO_MODEL,
    WordAnswers,
)
from omnia.plugins.samples.sample.movie_listening.scene.page import SceneLink
from omnia.plugins.samples.sample.scope import FeatureScope

_ASKED = {"card_id": 7, "text": "bags", "line": "Two bags.", "ask": "4"}
_FOUND = {
    "cards": [
        {
            "note_id": 1,
            "note_type": "Words",
            "title": "bag",
            "fields": [{"name": "Meaning", "text": "cái túi", "kind": "text"}],
        }
    ]
}


class _Scene:
    """A film card on screen, a text model, and what the page was told."""

    def __init__(self, monkeypatch) -> None:
        self.reply: object = '{"vi": "túi"}'
        self.prompts: list[str] = []
        self.told: list[dict] = []
        self.jobs: list = []
        self.model = True
        self.reviewer = types.SimpleNamespace(card=types.SimpleNamespace(id=7))
        window = types.SimpleNamespace(reviewer=self.reviewer)
        monkeypatch.setattr(anki_compat, "main_window", lambda: window)
        monkeypatch.setattr(anki_compat, "current_card", lambda: self.reviewer.card)
        monkeypatch.setattr(anki_compat, "card_note_type_name", lambda _c: "Film")
        monkeypatch.setattr(anki_compat, "run_in_background", self._run)
        monkeypatch.setattr(
            SceneLink,
            "tell",
            lambda _s, kind, **v: self.told.append({"type": kind, **v}),
        )
        self.answers = self.with_(ScenePlayerNoteType(enabled=True))

    def with_(self, entry: ScenePlayerNoteType) -> WordAnswers:
        ctx = types.SimpleNamespace(providers=types.SimpleNamespace(llm=self._llm))
        scope = FeatureScope(ScenePlayerSettings(), {"Film": entry})
        self.answers = WordAnswers(ctx, SceneLink(scope))
        return self.answers

    def _llm(self, **_choice):
        if not self.model:
            raise RuntimeError("no key")
        return self

    def generate_text(self, prompt, *, system, temperature, max_tokens):
        self.prompts.append(prompt)
        if isinstance(self.reply, Exception):
            raise self.reply
        return self.reply

    def _run(self, op, *, on_success, on_failure, uses_collection):
        assert uses_collection is False

        def finish():
            try:
                result = op()
            except Exception as exc:
                on_failure(exc)
            else:
                on_success(result)

        self.jobs.append(finish)

    def look(self, **more):
        reply = self.answers.look({**_ASKED, **more}, self.reviewer)
        while self.jobs:
            self.jobs.pop()()
        return reply


@pytest.fixture
def scene(monkeypatch):
    yield _Scene(monkeypatch)
    services.revoke(LOOKUP)


class TestMyCardsFirst:
    def test_word_lookup_publishes_the_name_asked_for(self):
        assert LOOKUP == LOOKUP_CAPABILITY

    def test_a_word_i_have_is_told_at_once_and_no_model_is_asked(self, scene):
        services.provide(LOOKUP, lambda _word: _FOUND)

        assert scene.look()["mine"]["meaning"] == "cái túi"
        assert scene.prompts == []

    def test_not_for_a_phrase_nor_switched_off(self, scene):
        services.provide(LOOKUP, lambda _word: _FOUND)

        assert "mine" not in scene.look(text="two bags")
        scene.with_(ScenePlayerNoteType(enabled=True, my_cards_first=False))
        assert "mine" not in scene.look()

    def test_a_search_that_fails_is_a_word_i_do_not_have(self, scene):
        def broken(_word):
            raise RuntimeError("no collection")

        services.provide(LOOKUP, broken)

        assert scene.look() == {"ok": True, "asking": True}


class TestTheModel:
    def test_its_answer_follows_and_is_not_asked_for_twice(self, scene):
        assert scene.look() == {"ok": True, "asking": True}
        assert scene.told == [{"type": "meaning", "ask": "4", "vi": "túi"}]

        assert scene.look() == {"ok": True, "vi": "túi"}
        assert len(scene.prompts) == 1

    def test_a_failure_is_told_and_asked_again_the_next_time(self, scene):
        scene.reply = RuntimeError("busy")
        scene.look()
        assert scene.told[-1]["error"] == "busy"

        scene.reply = '{"vi": "túi"}'
        scene.look()
        assert scene.told[-1]["vi"] == "túi"

    def test_with_none_set_up_the_card_hears_why(self, scene):
        scene.model = False

        assert scene.look() == {"ok": True, "error": NO_MODEL}

    def test_a_card_that_is_gone_hears_nothing(self, scene):
        scene.answers.look(_ASKED, scene.reviewer)
        scene.reviewer.card = types.SimpleNamespace(id=8)
        scene.jobs.pop()()

        assert scene.told == []


class TestNotAnswered:
    def test_no_word_another_screen_or_switched_off(self, scene):
        assert scene.look(text=" ") == {"ok": False}
        assert scene.answers.look(_ASKED, object()) == {"ok": False}
        scene.with_(ScenePlayerNoteType(enabled=True, tap=False))
        assert scene.look() == {"ok": False}
