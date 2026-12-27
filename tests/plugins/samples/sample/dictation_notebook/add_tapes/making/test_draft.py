"""One tape before it is added."""

from __future__ import annotations

from omnia.plugins.samples.sample.dictation_notebook.add_tapes.making.draft import (
    DraftLine,
    TapeDraft,
    TapesDraft,
)
from tests.plugins.samples.sample.dictation_notebook.add_tapes.fakes import old_tape

_LINE = DraftLine(
    "A",
    "He's rowing home against the tied.",
    "Anh ấy đang chèo về nhà.",
    1.88,
    3.71,
    ("rowing home against the tied",),
    "He's rowing home against the tide.",
)


class TestALine:
    def test_its_row_has_its_times_widened_and_its_phrase_marked(self):
        assert _LINE.row == (
            "0:01.8 - 0:03.8 | He's [[rowing home against the tied]]. | Anh ấy đang chèo về nhà."
        )

    def test_the_sounds_words_get_a_phrase_of_their_own(self):
        taken = _LINE.as_heard()
        assert (taken.heard, taken.vi) == ("", _LINE.vi)
        assert "[[rowing home against the tide]]" in taken.row

    def test_a_phrase_that_is_still_there_stays(self):
        line = DraftLine("A", "He's holding hats.", heard="She's holding hats.")
        kept = DraftLine(**{**line.__dict__, "phrases": ("holding hats",)}).as_heard()
        assert kept.phrases == ("holding hats",)
        assert kept.as_heard() is kept

    def test_a_longer_line_is_looked_at_anew(self):
        line = DraftLine(
            "A",
            "Spoons have been arranged.",
            phrases=("have been arranged",),
            heard="Spoons have been arranged in a tray.",
        )
        assert line.as_heard().phrases == ("arranged in a tray",)


class TestATape:
    def test_only_the_ticked_lines_take_the_sounds_words(self):
        tape = TapeDraft(old_tape(), (_LINE, DraftLine("B", "x y", heard="x z")))
        taken = tape.taking(["A"])
        assert [x.letter for x in tape.doubts] == ["A", "B"]
        assert [x.letter for x in taken.doubts] == ["B"]
        assert taken.lines_field.count("<br>") == 1

    def test_discarding_deletes_the_sounds_read(self, tmp_path):
        folder = tmp_path / "draft"
        folder.mkdir()
        TapesDraft(folder).discard()
        assert not folder.exists()
