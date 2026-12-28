"""Writing a run's fixes: one undo step, and an edited note left alone."""

from __future__ import annotations

import sys
import types

import pytest

from omnia.plugins.intelligence.phrase_check.batch import FixWriter, PlannedFix
from omnia.plugins.intelligence.phrase_check.fixing import FixRule

_RULE = FixRule("Basic", "Sentence", "Fixed")


class _Note(dict):
    pass


class _Col:
    """Records the undo calls a write makes."""

    def __init__(self, notes):
        self.notes = notes
        self.calls: list = []

    def get_note(self, nid):
        if nid not in self.notes:
            from anki.errors import NotFoundError

            raise NotFoundError("gone")
        return self.notes[nid]

    def add_custom_undo_entry(self, name):
        self.calls.append(("entry", name))
        return 7

    def update_notes(self, notes):
        self.calls.append(("update", [dict(n) for n in notes]))

    def merge_undo_entries(self, position):
        self.calls.append(("merge", position))
        return "changes"


@pytest.fixture(autouse=True)
def _anki_errors(monkeypatch):
    errors = types.ModuleType("anki.errors")

    class NotFoundError(Exception):
        pass

    errors.NotFoundError = NotFoundError
    errors.InvalidInput = type("InvalidInput", (Exception,), {})
    monkeypatch.setitem(sys.modules, "anki.errors", errors)


def _fix(nid, after="fixed", before="", source="src"):
    return PlannedFix(nid, _RULE, source=source, before=before, after=after)


class TestTheWrite:
    def test_every_fix_lands_in_one_named_undo_step(self):
        col = _Col(
            {
                1: _Note(Sentence="src", Fixed=""),
                2: _Note(Sentence="src", Fixed=""),
            }
        )
        writer = FixWriter([_fix(1), _fix(2, "other")], "Fix phrases")

        assert writer.write(col) == "changes"
        assert [call[0] for call in col.calls] == ["entry", "update", "merge"]
        assert col.calls[0] == ("entry", "Fix phrases")
        assert [n["Fixed"] for n in col.calls[1][1]] == ["fixed", "other"]
        assert writer.written == 2 and writer.stale == 0

    def test_a_note_edited_since_the_check_is_left_alone(self):
        col = _Col({1: _Note(Sentence="src", Fixed="typed meanwhile")})
        writer = FixWriter([_fix(1)], "Fix phrases")

        writer.write(col)

        assert col.notes[1]["Fixed"] == "typed meanwhile"
        assert writer.stale == 1 and writer.written == 0

    def test_a_deleted_note_is_stale_and_nothing_opens_an_undo_step(self, monkeypatch):
        from omnia.core.system import anki_compat

        monkeypatch.setattr(anki_compat, "update_notes", lambda notes, col: "empty")
        col = _Col({})
        writer = FixWriter([_fix(9)], "Fix phrases")

        assert writer.write(col) == "empty"
        assert col.calls == [] and writer.stale == 1
