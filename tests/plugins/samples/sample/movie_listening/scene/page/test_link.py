"""Whose messages a feature of the film card answers, and what the page hears."""

from __future__ import annotations

import types

import pytest

from omnia.core.system import anki_compat
from omnia.plugins.samples.sample.movie_listening.player.config import (
    ScenePlayerNoteType,
    ScenePlayerSettings,
)
from omnia.plugins.samples.sample.movie_listening.scene.page import SceneLink
from omnia.plugins.samples.sample.scope import FeatureScope


@pytest.fixture
def reviewer(monkeypatch):
    reviewer = types.SimpleNamespace(card=types.SimpleNamespace(id=7))
    window = types.SimpleNamespace(reviewer=reviewer)
    monkeypatch.setattr(anki_compat, "main_window", lambda: window)
    monkeypatch.setattr(anki_compat, "card_note_type_name", lambda _c: "Film")
    return reviewer


def _link(note_type: str = "Film") -> SceneLink:
    entries = {note_type: ScenePlayerNoteType(enabled=True)}
    return SceneLink(FeatureScope(ScenePlayerSettings(), entries))


class TestWhoAsks:
    def test_the_card_on_screen(self, reviewer):
        assert _link().card({"card_id": 7}, reviewer) is reviewer.card

    def test_not_a_card_that_is_gone_another_screen_or_another_note_type(
        self, reviewer
    ):
        assert _link().card({"card_id": 8}, reviewer) is None
        assert _link().card({"card_id": 7}, object()) is None
        assert _link("Basic").card({"card_id": 7}, reviewer) is None


class TestWhatThePageHears:
    def test_one_message_where_it_listens(self, monkeypatch):
        ran: list[str] = []
        monkeypatch.setattr(anki_compat, "reviewer_eval", ran.append)

        SceneLink.tell("meaning", ask="3", vi="túi")

        assert "window.omniaScene.take(" in ran[0]
        assert '"type": "meaning", "ask": "3"' in ran[0]
