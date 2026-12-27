"""A note made elsewhere, told apart by what is in its fields."""

from __future__ import annotations

import pytest

from omnia.plugins.samples.sample.dictation_notebook.add_tapes.reading import (
    OldLine,
    OldNoteReader,
    OldTape,
)

FIELDS = {
    "No": "Set 9<br/>Test 02:\n1",
    "Answer": "b",
    "Translation": "<div>A) Cô ấy đang trồng cây</div><div>* B) Con thuyền rời bến</div>",
    "Photo": '<img src="pier &amp; sea.jpg" />',
    "SoundQ": "[sound:Test 2 - 1.mp3]",
    "Script": "<div>A) She's planting a tree</div><div>*B) A boat is leaving</div>",
    "Question": "Listen<div>A &nbsp; B</div>",
}


class TestRead:
    def test_every_part_is_found_by_what_it_is(self):
        assert OldNoteReader().read(7, FIELDS) == OldTape(
            7,
            "Set 9 Test 02: 1",
            "Test 2 - 1.mp3",
            "pier & sea.jpg",
            "B",
            (
                OldLine("A", "She's planting a tree.", "Cô ấy đang trồng cây."),
                OldLine("B", "A boat is leaving.", "Con thuyền rời bến."),
            ),
        )

    def test_the_fields_may_have_any_name_and_order(self):
        renamed = {f"Field {n}": v for n, v in enumerate(reversed(FIELDS.values()))}

        tape = OldNoteReader().read(7, renamed)
        assert tape and tape.lines[1].vi == "Con thuyền rời bến."
        assert (tape.name, tape.slug) == ("", "note-7")

    @pytest.mark.parametrize("gone", ["SoundQ", "Script"])
    def test_no_tape_without_a_sound_or_its_lines(self, gone):
        assert OldNoteReader().read(7, {**FIELDS, gone: ""}) is None

    def test_picture_translation_and_answer_may_be_missing(self):
        fields = {**FIELDS, "Photo": "", "Translation": "", "Answer": "e"}

        tape = OldNoteReader().read(7, fields)
        assert tape and (tape.photo, tape.answer, tape.lines[0].vi) == ("", "", "")


class TestItsName:
    @pytest.mark.parametrize(
        ("name", "slug", "label"),
        [
            ("Set 9 Test 02: 1", "set-09-test-02-01", "T2 · Q1"),
            ("Track 7", "track-07", "Tape 7"),
            ("At the café", "at-the-cafe", ""),
            ("", "note-3", ""),
        ],
    )
    def test_sorts_and_stands_on_the_cassette(self, name, slug, label):
        tape = OldTape(3, name, "x.mp3")
        assert (tape.slug, tape.label) == (slug, label)
