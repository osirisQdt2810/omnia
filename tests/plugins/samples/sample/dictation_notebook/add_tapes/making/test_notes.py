"""The old notes found, and the new ones written."""

from __future__ import annotations

import copy

import pytest

from omnia.plugins.samples.sample.dictation_notebook.add_tapes.making.draft import (
    DraftLine,
    TapeDraft,
)
from omnia.plugins.samples.sample.dictation_notebook.add_tapes.making.job import (
    NOT_CUT,
)
from omnia.plugins.samples.sample.dictation_notebook.add_tapes.making.notes import (
    FIELDS,
    TapeNotes,
)
from tests.plugins.samples.sample.dictation_notebook.add_tapes.fakes import old_tape

NOTE_TYPE = "Dictation Notebook"
_OLD = {
    "No": "Set 9 Test 02: 2",
    "Sound": "[sound:2.mp3]",
    "Script": "A) She's reading<br>B) He's tying his shoelaces",
}


class _Note(dict):
    def __init__(self, fields):
        super().__init__(fields)
        self.tags = []


class _Collection:
    """What :class:`TapeNotes` uses of Anki's collection; a search finds by the note type."""

    def __init__(self, old=(), made=()):
        self.old = {n: _Note(f) for n, f in enumerate(old, 1)}
        self.made = {n: _Note({"ID": i}) for n, i in enumerate(made, 100)}
        self.added, self.queries = [], []
        self.models = self.decks = self

    def find_notes(self, query):
        self.queries.append(query)
        return list(self.old if query.startswith('"deck:') else self.made)

    def get_note(self, note_id):
        return {**self.old, **self.made}[note_id]

    def by_name(self, name):
        return name

    def id(self, name, create=True):
        self.deck = name
        return 7

    def new_note(self, _model):
        return _Note(dict.fromkeys(FIELDS, ""))

    def add_notes(self, requests):
        """All at once: added one by one, a long list pushes the undo step out."""
        assert not self.added
        self.added = [(request.note, request.deck_id) for request in requests]

    def add_custom_undo_entry(self, _label):
        return 3

    def merge_undo_entries(self, step):
        return f"changes {step}"


def _tape(number=1, **more):
    lines = (DraftLine("A", "He's holding hats.", "Mũ", 1, 2, ("holding hats",)),)
    return TapeDraft(old_tape(number, photo="a & b.jpg"), lines, "Hats & co", **more)


class TestTheOldNotes:
    def test_found_by_name_and_only_read(self):
        col = _Collection([{**_OLD, "No": "Set 9 Test 10: 1"}, _OLD, {"Front": "x"}])
        before = copy.deepcopy(col.old)

        tapes = TapeNotes(NOTE_TYPE).old("Listening::Set 9", col)

        assert [t.slug for t in tapes] == ["set-09-test-02-02", "set-09-test-10-01"]
        assert col.old == before and col.added == []
        assert col.queries == ['"deck:Listening::Set 9" -"note:Dictation Notebook"']


class TestWrite:
    def test_each_tape_is_a_note_in_one_step(self):
        notes, col = TapeNotes(NOTE_TYPE), _Collection()

        assert notes.write(col, "Listening::Set 9", [_tape(1), _tape(2)]) == "changes 3"

        assert (notes.added, col.deck) == (2, "Dictation Notebook::Set 9")
        note, deck = col.added[0]
        assert (deck, note.tags) == (7, ["dictation::set-9"])
        assert dict(note) == {
            "ID": "set-09-test-02-01",
            "Title": "Hats &amp; co",
            "Tape": "T2 · Q1",
            "Photo": '<img src="a &amp; b.jpg">',
            "Audio": '<audio src="1.mp3" preload="metadata"></audio>',
            "Lines": "0:01.0 - 0:02.0 | He's [[holding hats]]. | Mũ",
            "Answer": "A",
            "Source": "Set 9 Test 02: 1",
        }

    def test_one_that_is_there_and_one_that_failed_are_left_out(self):
        notes, col = TapeNotes(NOTE_TYPE), _Collection(made=["set-09-test-02-01"])

        notes.write(col, "x", [_tape(1), _tape(2, problem=NOT_CUT), _tape(3), _tape(3)])

        assert [note["ID"] for note, _deck in col.added] == ["set-09-test-02-03"]

    @pytest.mark.parametrize(
        ("parent", "deck"),
        [("", "Dictation Notebook::Set 9"), ("A::Dictation ", "A::Dictation::Set 9")],
    )
    def test_the_deck_keeps_the_old_ones_last_name(self, parent, deck):
        assert TapeNotes(NOTE_TYPE, parent).deck("Listening::Set 9") == deck
