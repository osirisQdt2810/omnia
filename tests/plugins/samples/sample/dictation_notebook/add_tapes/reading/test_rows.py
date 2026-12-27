"""The lines of a script, however they are lettered."""

from __future__ import annotations

import pytest

from omnia.plugins.samples.sample.dictation_notebook.add_tapes.reading import (
    LetteredRows,
)

_TWO = {"A": "She's planting a tree.", "B": "A boat is leaving."}


class TestRead:
    @pytest.mark.parametrize(
        "field",
        [
            "(A) She's planting a tree.<br>(B) A boat is leaving.",
            "<div>A. She’s planting a tree</div><div>B. a boat is leaving</div>",
            "<div>8. A) She's planting a tree</div><div>* B)A boat is leaving</div>",
            "<div>10 A)She's planting&nbsp;a tree.</div><div>*(B) A boat is leaving.</div>",
            "<div>1.) She's planting a tree</div><div>B) A boat is leaving</div>",
            "8.<br>A) She's planting a tree<br>B) A boat is leaving",
            "A) She's planting a tree<br>2)<br>B) A boat is leaving",
            "(A) She's planting a<br>tree.<br>(B) A boat is<br>leaving.",
            "(A) She 's planting a tree.<br>(B) A boat /bəʊt/ is leaving.",
        ],
    )
    def test_every_way_of_lettering(self, field):
        assert LetteredRows.read(field) == _TWO

    @pytest.mark.parametrize(
        "field",
        [
            "",
            "Listen and choose the best answer.<div>A &nbsp; B &nbsp; C &nbsp; D</div>",
            "A) Only one line",
            "B) She's planting a tree<br>C) A boat is leaving",
            "A) She's planting a tree<br>C) A boat is leaving",
            "He says: hello<br>A) She's planting a tree",
        ],
    )
    def test_what_is_no_script(self, field):
        assert LetteredRows.read(field) == {}


class TestTidy:
    def test_the_notes_own_marks_are_not_the_learners(self):
        assert LetteredRows.tidy("the [[door]] | is open") == "The door is open."

    def test_a_slash_between_words_is_no_pronunciation(self):
        assert LetteredRows.tidy("An open/closed sign") == "An open/closed sign."
