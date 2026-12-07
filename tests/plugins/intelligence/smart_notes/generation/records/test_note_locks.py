"""Tests for the per-note helpers shared by Smart Notes' background writers."""

from __future__ import annotations

from omnia.plugins.intelligence.smart_notes.generation.records.note_locks import (
    NoteLocks,
    note_fields,
    note_type_name,
)


class _Note:
    def __init__(self, fields, note_type=None):
        self._fields = dict(fields)
        self._note_type = note_type

    def keys(self):
        return list(self._fields)

    def __getitem__(self, key):
        return self._fields[key]

    def __setitem__(self, key, value):
        self._fields[key] = value

    def note_type(self):
        return self._note_type


class TestNoteLocks:
    def test_a_free_note_is_acquired_once(self):
        locks = NoteLocks()
        assert locks.try_acquire(1) is True
        assert 1 in locks
        assert locks.try_acquire(1) is False

    def test_release_frees_it_and_is_safe_when_not_held(self):
        locks = NoteLocks()
        locks.try_acquire(1)
        locks.release(1)
        locks.release(2)
        assert 1 not in locks
        assert locks.try_acquire(1) is True

    def test_notes_are_locked_independently(self):
        locks = NoteLocks()
        locks.try_acquire(1)
        assert locks.try_acquire(2) is True


class TestNoteHelpers:
    def test_note_type_name_reads_the_note_type(self):
        assert note_type_name(_Note({}, {"name": "Vocab"})) == "Vocab"

    def test_note_type_name_is_empty_when_unreadable(self):
        assert note_type_name(_Note({}, None)) == ""
        assert note_type_name(object()) == ""

    def test_note_fields_is_a_copy(self):
        note = _Note({"Word": "cat"})
        fields = note_fields(note)
        note["Word"] = "dog"
        assert fields == {"Word": "cat"}
