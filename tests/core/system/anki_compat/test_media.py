"""The collection's media folder (``core/system/anki_compat/media``)."""

from __future__ import annotations

import pytest

from omnia.core.system.anki_compat import (
    media_still_referenced,
)


class TestWritingMediaFromAWorker:
    def test_it_goes_through_the_main_thread(self, monkeypatch):
        # The one piece of collection access inside the generation op. If it stopped hopping,
        # the op would be touching the collection from a thread Anki does not expect.
        from omnia.core.system import anki_compat

        hopped: list = []
        monkeypatch.setattr(
            anki_compat,
            "call_on_main_and_wait",
            lambda work: hopped.append(True) or work(),
        )

        class _Media:
            def write_data(self, filename, data):
                return "stored-" + filename

        class _Window:
            col = type("C", (), {"media": _Media()})()

        monkeypatch.setattr(anki_compat, "main_window", lambda: _Window())

        assert anki_compat.add_media_file("a.mp3", b"x") == "stored-a.mp3"
        assert hopped == [True], "the media write never left the worker thread"

    def test_an_explicit_collection_is_used_as_given(self, monkeypatch):
        # The caller named the collection and, by doing so, said it is already on a thread
        # entitled to touch it — hopping again would be a pointless round trip.
        from omnia.core.system import anki_compat

        monkeypatch.setattr(
            anki_compat,
            "call_on_main_and_wait",
            lambda work: (_ for _ in ()).throw(AssertionError("hopped needlessly")),
        )

        class _Media:
            def write_data(self, filename, data):
                return "direct-" + filename

        col = type("C", (), {"media": _Media()})()

        assert anki_compat.add_media_file("b.mp3", b"y", col) == "direct-b.mp3"

    def test_a_closed_collection_is_reported_not_an_attribute_error(self, monkeypatch):
        # Anki closing: the main window is still there but its collection is gone. The write
        # must say so in a way a long pass can stop on, not as an AttributeError on None.
        from omnia.core.system import anki_compat

        monkeypatch.setattr(anki_compat, "call_on_main_and_wait", lambda work: work())
        monkeypatch.setattr(
            anki_compat, "main_window", lambda: type("W", (), {"col": None})()
        )

        with pytest.raises(anki_compat.CollectionClosedError):
            anki_compat.add_media_file("c.mp3", b"z")


class TestAskingWhoElseStillPlaysAFile:
    """Before a regenerated field's old audio is trashed, who else points at it.

    A filename is not owned by the note that created it: *Notes → Create Copy* leaves two notes
    carrying the same ``[sound:omnia-….mp3]``. Regenerating the original stops IT referencing
    the file, and trashing on that basis alone silences the copy.
    """

    class _Col:
        def __init__(self, hits=None):
            self.queries: list = []
            self._hits = hits or {}

        def find_notes(self, query):
            self.queries.append(query)
            for needle, result in self._hits.items():
                if needle in query:
                    return result
            return []

    def test_nothing_to_check_asks_nothing(self):
        col = self._Col()

        assert media_still_referenced([], col=col) == set()
        assert col.queries == []

    def test_the_common_case_costs_one_query(self):
        """The search scans every note, so one query per file scans the collection per file.

        A slice of 25 notes would scan it 25 times, on every slice, for a check that almost
        always comes back empty.
        """
        col = self._Col()

        assert media_still_referenced(["a.mp3", "b.mp3"], col=col) == set()
        assert len(col.queries) == 1
        assert "a.mp3" in col.queries[0] and "b.mp3" in col.queries[0]

    def test_it_excludes_no_note_at_all(self):
        """Deliberately: the note just written is frequently the referent that matters.

        Anki's ``add_data_to_folder_uniquely`` hashes before it renames, so byte-identical
        media comes back under the SAME filename. A regeneration producing identical audio
        therefore leaves the note pointing at the very file its old value pointed at. An
        "ignore the notes I just wrote" argument would hide that note and trash a live file —
        silencing exactly the notes a re-run had just regenerated.
        """
        col = self._Col()

        media_still_referenced(["a.mp3"], col=col)

        assert "-nid" not in col.queries[0]

    def test_a_hit_is_narrowed_to_the_file_that_caused_it(self):
        # Only then is it worth paying for a query per file.
        col = self._Col(hits={"b.mp3": [42]})

        still = media_still_referenced(["a.mp3", "b.mp3"], col=col)

        assert still == {"b.mp3"}

    def test_a_search_that_will_not_run_trashes_nothing(self):
        """The safe default is keeping the file: one costs disk, the other costs audio."""

        class _Broken:
            def find_notes(self, query):
                raise RuntimeError("invalid search")

        assert media_still_referenced(["a.mp3"], col=_Broken()) == {"a.mp3"}

    def test_a_field_name_with_brackets_survives_the_query(self):
        """Media is named ``omnia-<nid>-<field>.<ext>`` and real field names look like
        ``Example 1 (audio)``. Anki rejects an UNRECOGNISED escape outright, so escaping the
        brackets "to be safe" would turn every such check into the error path above."""
        col = self._Col()

        media_still_referenced(["omnia-1-Example 1 (audio).mp3"], col=col)

        assert "(audio)" in col.queries[0]

    def test_wildcards_in_a_name_cannot_match_other_files(self):
        col = self._Col()

        media_still_referenced(["a*b_c.mp3"], col=col)

        assert "a\\*b\\_c.mp3" in col.queries[0]


class TestAskingAboutAWholeNoteTypesFiles:
    """A long list is answered by reading the notes once, never by a search per name."""

    @staticmethod
    def _col(*fields):
        rows = [(f,) for f in fields]
        return type(
            "C", (), {"db": type("D", (), {"execute": lambda _s, _q: iter(rows)})()}
        )()

    def test_every_way_a_field_names_a_file_counts(self):
        many = [f"omnia-9-gone {i}.mp3" for i in range(60)]
        named = {
            "omnia-1-Say (family).mp3": "[sound:omnia-1-Say (family).mp3]",
            "omnia-2-a.mp3": '<audio src="omnia-2-a.mp3"></audio>',
            "omnia-3-a.png": "<img src='omnia-3-a.png'>",
            "omnia-4-Tom's & co.mp3": "x\x1f[sound:omnia-4-Tom's &amp; co.mp3]",
            "omnia-5-a b.png": '<img src="omnia-5-a%20b.png">',
        }
        col = self._col(*named.values())

        assert media_still_referenced([*many, *named], col) == set(named)

    def test_notes_that_cannot_be_read_trash_nothing(self):
        many = [f"{i}.mp3" for i in range(60)]
        assert media_still_referenced(many, object()) == set(many)
