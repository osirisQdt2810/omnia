"""``core/language/i18n/help``: a setting's ⓘ explanation in titled sections (TODO 38)."""

from __future__ import annotations

import copy

import pytest

from omnia.core.language.i18n import Help, Text, set_language, tr

_HELP = Help(
    what=Text("The pause before it flips.", "Khoảng chờ trước khi lật."),
    why=Text("Time to read.", "Thời gian để đọc."),
    example=(Text("3 s.", "3 giây."), Text("0 flips at once.", "0 là lật ngay.")),
)


class TestBuilding:
    def test_both_halves_have_the_same_sections_and_bullets(self):
        assert str(_HELP) == (
            "What it is\n• The pause before it flips.\nWhat it's for\n• Time to read.\n"
            "Example\n• 3 s.\n• 0 flips at once."
        )
        assert _HELP.vi == (
            "Là gì\n• Khoảng chờ trước khi lật.\nĐể làm gì\n• Thời gian để đọc.\n"
            "Ví dụ\n• 3 giây.\n• 0 là lật ngay."
        )

    def test_sections_are_written_in_their_order_whatever_the_keywords_order(self):
        built = Help(
            watch_out=Text("C.", "C."),
            formula=Text("B.", "B."),
            why=Text("W.", "W."),
            what=Text("A.", "A."),
        )
        assert [t for t, _b in Help.sections(built)] == [
            "What it is",
            "What it's for",
            "Formula",
            "Watch out",
        ]

    def test_what_and_why_are_required(self):
        with pytest.raises(ValueError):
            Help(what=Text("A.", "A."), why=())

    def test_a_bullet_must_be_one_line_and_a_pair(self):
        with pytest.raises(ValueError):
            Help(what=Text("A.\nB.", "A.\nB."), why=Text("W.", "W."))
        with pytest.raises(ValueError):
            Help(what=Text("A."), why=Text("W.", "W."))

    def test_it_reads_in_the_interface_language_and_copies_as_its_pair(self):
        set_language("vi")
        try:
            assert tr(_HELP).startswith("Là gì\n• Khoảng chờ")
        finally:
            set_language("en")
        copied = copy.deepcopy(_HELP)
        assert copied == _HELP and copied.vi == _HELP.vi


class TestReadingBack:
    def test_a_sectioned_text_reads_back_in_either_language(self):
        assert Help.sections(_HELP.vi)[0] == ("Là gì", ["Khoảng chờ trước khi lật."])

    def test_a_plain_help_is_not_sectioned(self):
        assert Help.sections("Then it flips.\n• Off: it waits.") is None

    def test_a_title_with_no_bullet_is_not_sectioned(self):
        assert Help.sections("What it is\n• A.\nExample") is None

    def test_a_typographic_apostrophe_is_the_same_title(self):
        assert Help.is_title("What it’s for")


class TestWrittenAtRunTime:
    def test_bullets_already_resolved_get_the_titles_of_the_language(self):
        set_language("vi")
        try:
            text = Help.written(what=["Một."], formula=["a + b"], watch_out=[])
        finally:
            set_language("en")
        assert text == "Là gì\n• Một.\nCông thức\n• a + b"

    def test_an_unknown_section_is_refused(self):
        with pytest.raises(ValueError):
            Help.written(notes=["x"])
