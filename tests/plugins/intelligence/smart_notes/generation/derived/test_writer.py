"""Writing a refresh: one named undo step, only changed fields, and an edit made meanwhile kept."""

from __future__ import annotations

from omnia.plugins.intelligence.smart_notes.generation.derived import (
    DerivedWriter,
    FieldChange,
)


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


def _change(nid, field="Pick", before="glad", value="cheerful"):
    return FieldChange(nid, field, before, value)


class TestTheWrite:
    def test_every_change_lands_in_one_named_undo_step(self):
        col = _Col({1: _Note(Pick="glad"), 2: _Note(Pick="glad", Name="a.mp3")})
        writer = DerivedWriter(
            [_change(1), _change(2), _change(2, "Name", "a.mp3", "b.mp3")],
            "Omnia: refresh derived fields",
        )

        assert writer.write(col) == "changes"
        assert [call[0] for call in col.calls] == ["entry", "update", "merge"]
        assert col.calls[0] == ("entry", "Omnia: refresh derived fields")
        assert col.calls[1][1] == [
            {"Pick": "cheerful"},
            {"Pick": "cheerful", "Name": "b.mp3"},
        ]
        assert (writer.written, writer.notes, writer.stale) == (3, 2, 0)

    def test_a_field_changed_since_it_was_read_is_left_alone(self):
        col = _Col({1: _Note(Pick="typed meanwhile")})
        writer = DerivedWriter([_change(1)], "label")

        writer.write(col)

        assert col.notes[1]["Pick"] == "typed meanwhile"
        assert (writer.written, writer.stale) == (0, 1)

    def test_nothing_to_write_opens_no_undo_step(self):
        col = _Col({})
        writer = DerivedWriter([_change(1)], "label")

        writer.write(col)

        assert col.calls == []
        assert writer.stale == 1

    def test_the_clips_a_refresh_replaced_are_trashed_with_the_same_collection(
        self, monkeypatch
    ):
        from omnia.core.system import anki_compat

        col = _Col({1: _Note(Say="[sound:omnia-1-Say-a.mp3]"), 2: _Note(Say="edited")})
        asked: list = []
        monkeypatch.setattr(
            anki_compat, "media_still_referenced", lambda names, c=None: set()
        )
        monkeypatch.setattr(
            anki_compat,
            "trash_media_files",
            lambda names, c=None: asked.append((names, c, [k for k, _ in col.calls])),
        )
        change = ("Say", "[sound:omnia-1-Say-a.mp3]", "[sound:omnia-1-Say-b.mp3]")

        DerivedWriter([_change(1, *change), _change(2, *change)], "label").write(col)

        # The clip note 1 stopped playing, and the one made for note 2 that it never took.
        assert asked == [
            (
                ["omnia-1-Say-a.mp3", "omnia-1-Say-b.mp3"],
                col,
                ["entry", "update", "merge"],
            )
        ]
