"""An answer written into a field: after what it holds, or in its place."""

from __future__ import annotations

import pytest

from omnia.core.system import anki_compat
from omnia.plugins.intelligence.assistant_panel.saving import AnswerWriter


@pytest.fixture
def notes(monkeypatch) -> dict[int, dict[str, str]]:
    kept = {601: {"Notes": "old", "Empty": ""}}

    def run(op, *, on_success, on_failure):
        try:
            changes = op("col")
        except Exception as exc:
            on_failure(exc)
        else:
            on_success(changes)

    monkeypatch.setattr(anki_compat, "run_collection_op", run)
    monkeypatch.setattr(
        anki_compat, "get_note_or_none", lambda nid, _col: kept.get(nid)
    )
    monkeypatch.setattr(anki_compat, "update_notes", lambda _notes, _col: "changes")
    return kept


class TestSaving:
    def test_it_goes_after_what_is_there(self, notes):
        said: list[str] = []

        AnswerWriter().save(601, "Notes", "<p>new</p>", False, said.append)
        AnswerWriter().save(601, "Empty", "<p>new</p>", False, said.append)

        assert notes[601] == {"Notes": "old<br><br><p>new</p>", "Empty": "<p>new</p>"}
        assert said == ["", ""]

    def test_or_in_its_place(self, notes):
        AnswerWriter().save(601, "Notes", "new", True, lambda _error: None)

        assert notes[601]["Notes"] == "new"

    def test_a_note_or_field_that_is_gone_writes_nothing_and_says_so(self, notes):
        said: list[str] = []

        AnswerWriter().save(602, "Notes", "new", True, said.append)
        AnswerWriter().save(601, "Gone", "new", True, said.append)

        assert all("nothing was saved" in text for text in said) and len(said) == 2
        assert notes[601]["Notes"] == "old"
