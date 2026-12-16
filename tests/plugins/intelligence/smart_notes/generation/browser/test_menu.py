"""The Browser action's scope: note types found by id, a note-type node's notes by note."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from omnia.core.system import anki_compat
from omnia.plugins.intelligence.smart_notes.config import (
    SmartNotesFieldConfig,
    SmartNotesNoteTypeConfig,
    SmartNotesSettings,
)
from omnia.plugins.intelligence.smart_notes.generation.browser.menu import (
    _scope,
    _sidebar_note_ids,
)

_IDS = {"Vocab_EN": 11, "Vocab EN": 22}


@pytest.fixture
def searches(monkeypatch):
    asked: list[tuple[str, str]] = []

    def find_note_ids(query):
        asked.append(("notes", query))
        return {"mid:11 nid:1,2,3": [2], "mid:11": [7, 8]}.get(query, [])

    def find_card_note_ids(query):
        asked.append(("cards", query))
        return [9]

    monkeypatch.setattr(anki_compat, "note_type_id", lambda name: _IDS.get(name))
    monkeypatch.setattr(anki_compat, "find_note_ids", find_note_ids)
    monkeypatch.setattr(anki_compat, "find_card_note_ids", find_card_note_ids)
    return asked


def _settings(*names: str) -> SmartNotesSettings:
    return SmartNotesSettings(
        note_types=[
            SmartNotesNoteTypeConfig(
                note_type=name,
                base_field="Word",
                fields=[SmartNotesFieldConfig(field="Synonyms", enabled=True)],
            )
            for name in names
        ]
    )


class TestTheScope:
    def test_a_type_is_searched_by_its_id_not_its_glob_name(self, searches):
        note_types, ids, _fields = _scope(_settings("Vocab_EN"), [1, 2, 3])

        assert searches == [("notes", "mid:11 nid:1,2,3")]
        assert (note_types, ids) == (["Vocab_EN"], [2])

    def test_a_configured_type_the_collection_lacks_is_passed_over(self, searches):
        assert _scope(_settings("Gone"), [1]) == ([], [], [])
        assert searches == []


def _item(kind: str, **names: str) -> SimpleNamespace:
    return SimpleNamespace(item_type=SimpleNamespace(name=kind), **names)


class TestTheSidebar:
    def test_a_note_type_node_gives_its_notes_even_those_with_no_card(self, searches):
        assert _sidebar_note_ids(_item("NOTETYPE", name="Vocab_EN")) == [7, 8]
        assert searches == [("notes", "mid:11")]

    def test_a_deck_node_gives_its_cards_notes(self, searches):
        assert _sidebar_note_ids(_item("DECK", full_name="Lang::EN")) == [9]
        assert searches == [("cards", 'deck:"Lang::EN"')]

    def test_any_other_node_is_no_target(self, searches):
        assert _sidebar_note_ids(_item("TAG", name="x")) is None
