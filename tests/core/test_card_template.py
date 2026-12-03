"""The shared reader of a card template's typing boxes."""

from __future__ import annotations

import pytest

from omnia.core.lang.card_template import asks_typing, type_answer_fields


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
