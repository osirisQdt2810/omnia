"""The lines that differ from the sound, held against it, and the ticks."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.gui import aqt_stubs  # noqa: F401  (installs the stubs)

from omnia.gui.samples.sample.dictation_notebook.add_tapes.doubts import (  # isort: skip
    DoubtSheet,
    held_against,
)
from omnia.plugins.samples.sample.dictation_notebook.add_tapes.making.draft import (  # isort: skip
    DraftLine,
    TapeDraft,
    TapesDraft,
)
from omnia.plugins.samples.sample.dictation_notebook.add_tapes.making.job import (  # isort: skip
    NOT_CUT,
)
from tests.plugins.samples.sample.dictation_notebook.add_tapes.fakes import (  # isort: skip
    old_tape,
)


def _tape(number: int, *heard: str) -> TapeDraft:
    lines = [
        DraftLine(letter, "Against the well.", heard=said)
        for letter, said in zip("ABC", heard, strict=False)
    ]
    return TapeDraft(old_tape(number), tuple(lines))


class TestHeldAgainst:
    def test_only_the_words_that_differ_are_told_apart(self):
        assert held_against("Rowing against the tied.", "Rowing against the tide.") == (
            [("Rowing against the", False), ("tied.", True)],
            [("Rowing against the", False), ("tide.", True)],
        )

    def test_a_word_too_many_and_signs_that_do_not_count(self):
        note, sound = held_against("Its a small, boat", "It’s a boat.")

        assert note == [("Its", True), ("a", False), ("small,", True), ("boat", False)]
        assert sound == [("It’s", True), ("a", False), ("boat.", False)]


class TestTheTicks:
    @pytest.fixture
    def sheet(self) -> DoubtSheet:
        tapes = [_tape(1, "", "Against the wall."), _tape(2, "At the wall.")]
        return DoubtSheet(TapesDraft(Path(), tapes))

    def test_all_start_ticked(self, sheet):
        first, second = sheet.chosen()

        assert [line.text for line in first.lines] == [
            "Against the well.",
            "Against the wall.",
        ]
        assert second.lines[0].text == "At the wall."

    def test_a_line_left_as_the_note_has_it(self, sheet):
        sheet.tick(0, False)
        sheet.tick(7, True)
        assert sheet.ticks() == {"taken": [1]}
        assert sheet.chosen()[0].lines[1].text == "Against the well."

        sheet.tick_all(False)
        assert sheet.ticks() == {"taken": []}
        sheet.tick_all(True)
        assert sheet.ticks() == {"taken": [0, 1]}

    def test_the_line_a_number_stands_for(self, sheet):
        tape, line = sheet.line(1)

        assert (tape.old.note_id, line.letter) == (2, "A")
        assert sheet.line(-1) is None and sheet.line(2) is None


class TestWhatThePageIsTold:
    def test_how_many_doubts_and_what_was_left_out(self):
        bad = [TapeDraft(old_tape(n), problem=NOT_CUT) for n in range(2, 9)]
        said = DoubtSheet(TapesDraft(Path(), [_tape(1, "x"), *bad])).payload()

        assert said["head"] == "Tapes ready: 1. Lines that differ from the sound: 1."
        assert sum(note.startswith("Left out:") for note in said["notes"]) == 5
        assert said["notes"][-1] == "And 2 more." and said["add"] == "Add tapes: 1"

    def test_nothing_to_look_at(self):
        said = DoubtSheet(TapesDraft(Path(), [_tape(1, "")])).payload()

        assert said["doubts"] == [] and said["notes"] == [] and said["ready"]
        assert said["tapes"][0]["lines"] == 1

    def test_no_tape_at_all_cannot_be_added(self):
        assert not DoubtSheet(TapesDraft(Path())).payload()["ready"]
