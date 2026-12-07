"""The shared reader of a card template: typing boxes, the fields only the back shows, clozes."""

from __future__ import annotations

import pytest

from omnia.core.language.notes.card_template import (
    answer_only_fields,
    asks_typing,
    cloze_answers,
    cloze_fields,
    type_answer_fields,
)


class TestTypeAnswerFields:
    @pytest.mark.parametrize(
        ("source", "fields"),
        [
            ("{{Front}}<br>{{type:Word}}", ["Word"]),
            ("{{type:cloze:Text}}", ["Text"]),
            ("{{type:nc:Word}} {{type:Meaning}}", ["Word", "Meaning"]),
            ("{{ type:Word }}", ["Word"]),
            ("{{Front}} {{edit:Word}} {{#type}}x{{/type}}", []),
            ("{{Type}} {{typeWord}}", []),
            ("", []),
        ],
    )
    def test_the_fields_asked_for(self, source, fields):
        assert type_answer_fields(source) == fields
        assert asks_typing(source) is bool(fields)


_BASIC_FRONT = "{{Front}}"
_BASIC_BACK = "{{FrontSide}}\n\n<hr id=answer>\n\n{{Back}}"


class TestTheFieldsOnlyTheBackShows:
    def test_basic_answers_with_its_back(self):
        assert answer_only_fields(_BASIC_FRONT, _BASIC_BACK) == ["Back"]

    def test_the_reversed_card_answers_with_its_front(self):
        back = "{{FrontSide}}\n\n<hr id=answer>\n\n{{Front}}"

        assert answer_only_fields("{{Back}}", back) == ["Front"]

    def test_they_come_in_the_backs_order_once_each(self):
        back = "{{FrontSide}}{{Answer}}<br>{{Notes}}{{Answer}}"

        assert answer_only_fields("{{Prompt}}", back) == ["Answer", "Notes"]

    def test_a_field_the_front_shows_with_a_filter_is_still_on_the_front(self):
        assert answer_only_fields("{{text:Word}}", "{{Word}}{{Meaning}}") == ["Meaning"]

    def test_markers_specials_boxes_clozes_and_speech_are_not_shown_fields(self):
        back = (
            "{{#Extra}}{{/Extra}}{{^Hint}}{{/Hint}}{{Tags}}{{Deck}}{{type:Word}}"
            "{{cloze:Text}}{{tts en_US voices=Apple:Word}}{{hint:Clue}}"
        )

        assert answer_only_fields("", back) == ["Clue"]

    def test_a_front_section_marker_does_not_hide_the_field_from_the_back(self):
        assert answer_only_fields("{{#Answer}}?{{/Answer}}", "{{Answer}}") == ["Answer"]


class TestClozes:
    def test_the_cloze_fields_are_the_ones_its_template_deletes_from(self):
        assert cloze_fields("{{cloze:Text}}<br>{{Back Extra}}") == ["Text"]
        assert cloze_fields("{{type:cloze:Text}}") == ["Text"]
        assert cloze_fields("{{Front}}") == []

    def test_the_answers_are_this_cards_deletions_in_order(self):
        text = "{{c1::Paris}} is the capital of {{c2::France}}, on the {{c1::Seine}}."

        assert cloze_answers(text, 1) == ["Paris", "Seine"]
        assert cloze_answers(text, 2) == ["France"]
        assert cloze_answers(text, 3) == []

    def test_a_hint_is_not_part_of_the_answer(self):
        assert cloze_answers("{{c1::Paris::a city}}", 1) == ["Paris"]

    def test_a_nested_deletion_reads_as_its_text(self):
        text = "{{c1::Ottawa, in {{c2::Ontario}}}}"

        assert cloze_answers(text, 1) == ["Ottawa, in Ontario"]
        assert cloze_answers(text, 2) == ["Ontario"]

    def test_an_unclosed_deletion_yields_nothing(self):
        assert cloze_answers("{{c1::Paris", 1) == []
