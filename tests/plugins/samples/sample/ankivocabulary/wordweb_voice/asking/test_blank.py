"""The blanks the wordweb page reports: kept in the order they are asked, the unusable left out."""

from __future__ import annotations

from omnia.plugins.samples.sample.ankivocabulary.wordweb_voice.asking import (
    FAMILY,
    OPPOSITE,
    SYNONYM,
    Blank,
)


class TestParsing:
    def test_they_are_asked_synonym_opposite_then_family(self):
        blanks = Blank.parse_all(
            {
                "blanks": [
                    {"kind": "fam", "answer": "robustness"},
                    {"kind": "syn", "answer": "sturdy"},
                    {"kind": "ant", "answer": "fragile"},
                ]
            }
        )

        assert [(b.kind, b.answer) for b in blanks] == [
            (SYNONYM, "sturdy"),
            (OPPOSITE, "fragile"),
            (FAMILY, "robustness"),
        ]

    def test_a_missing_blank_is_simply_not_asked(self):
        blanks = Blank.parse_all({"blanks": [{"kind": "syn", "answer": "sturdy"}]})

        assert [b.kind for b in blanks] == [SYNONYM]

    def test_an_empty_word_an_unknown_kind_and_a_second_of_one_kind_are_left_out(self):
        blanks = Blank.parse_all(
            {
                "blanks": [
                    {"kind": "syn", "answer": " "},
                    {"kind": "usage", "answer": "robust"},
                    {"kind": "ant", "answer": "fragile"},
                    {"kind": "ant", "answer": "weak"},
                    "not a blank",
                ]
            }
        )

        assert [(b.kind, b.answer) for b in blanks] == [(OPPOSITE, "fragile")]

    def test_a_report_that_is_not_a_list_has_no_blanks(self):
        assert Blank.parse_all({"blanks": "sturdy"}) == ()
        assert Blank.parse_all({}) == ()

    def test_markup_in_a_word_is_dropped(self):
        (blank,) = Blank.parse_all(
            {"blanks": [{"kind": "syn", "answer": "<b>sturdy</b>&nbsp;"}]}
        )

        assert blank.answer == "sturdy"

    def test_a_tag_inside_a_word_keeps_it_whole_and_a_break_is_a_space(self):
        inline, broken = Blank.parse_all(
            {
                "blanks": [
                    {"kind": "syn", "answer": "pay<b>off</b>"},
                    {"kind": "ant", "answer": "set<br>back"},
                ]
            }
        )

        assert (inline.answer, broken.answer) == ("payoff", "set back")


class TestABlank:
    def test_its_letter_and_sign(self):
        assert (Blank(SYNONYM, "Sturdy").letter, Blank(SYNONYM, "x").sign) == ("s", "≈")
        assert Blank(OPPOSITE, "'fragile").letter == "f"
        assert Blank(FAMILY, "robustness").sign == "⟲"
