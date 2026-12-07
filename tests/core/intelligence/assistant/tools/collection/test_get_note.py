"""``get_note`` over the stub collection (``tools/collection/get_note.py``)."""

from __future__ import annotations

from omnia.core.intelligence.assistant.tools.collection import GetNoteTool
from tests.core.intelligence.assistant.tools.rig import collection, ledger


class TestGetNote:
    def test_one_note_in_full_with_each_cards_schedule(self):
        book = ledger(first=9)

        result = GetNoteTool(book, collection()).run({"note_id": 603})

        assert result.sources == ("S9",)
        assert "Example: Children are resilient." in result.content
        assert 'Tags: "english"' in result.content
        assert "stability 15.0 days" in result.content and "recall" in result.content
        assert "2 lapses" in result.content

    def test_a_note_that_is_not_there_is_an_error(self):
        result = GetNoteTool(ledger(), collection()).run({"note_id": 1})

        assert result.error and "search_notes gives the ids" in result.content

    def test_the_label_names_the_note(self):
        label = GetNoteTool(ledger(), collection()).label({"note_id": 603})

        assert str(label) == "Reading note 603…"
