"""What "Hide" can reach in the card templates: the fields it cannot, and the blocks to pick."""

from __future__ import annotations

import pytest

from omnia.core.system import anki_compat
from omnia.gui.shell.settings.note_types import TemplateMarkOps

_TEMPLATES = [
    ("plain", "{{Word}}", "<p>{{Synonyms}}</p><b class=hint>≈ close</b>"),
    (
        "marked",
        "",
        '<p data-omnia-field="Synonyms">{{Synonyms}}</p><i id=note>Note</i>',
    ),
    ("scripted", "", "<script>'{{Synonyms}}'</script>"),
    ("fronted", "{{Synonyms}}", "{{FrontSide}}"),
    ("without", "", "{{Word}}"),
]
_ALL = [name for name, _front, _back in _TEMPLATES]


@pytest.fixture(autouse=True)
def templates(monkeypatch) -> None:
    monkeypatch.setattr(
        anki_compat, "note_type_template_sources", lambda name, col=None: _TEMPLATES
    )


@pytest.fixture
def unreadable(monkeypatch) -> None:
    def broken(name, col=None):
        raise RuntimeError("closed")

    monkeypatch.setattr(anki_compat, "note_type_template_sources", broken)


class TestMissing:
    def test_each_field_with_the_cards_that_show_it_out_of_reach(self):
        found = TemplateMarkOps().missing("Vocab", _ALL, ["Synonyms", "", "Synonyms"])

        assert found == {
            "cards": 5,
            "fields": [{"field": "Synonyms", "cards": ["scripted", "fronted"]}],
        }

    def test_a_field_omnia_marks_or_no_card_shows_is_not_warned_of(self):
        cards = ["plain", "marked", "without"]
        found = TemplateMarkOps().missing("Vocab", cards, ["Synonyms", "Antonyms"])

        assert found == {"cards": 3, "fields": []}

    def test_unreadable_templates_warn_of_nothing(self, unreadable):
        found = TemplateMarkOps().missing("Vocab", _ALL, ["Synonyms"])

        assert found == {"cards": 0, "fields": []}


class TestBlocks:
    def test_each_field_with_the_blocks_of_every_card_of_the_scope(self):
        found = TemplateMarkOps().blocks("Vocab", _ALL, ["Synonyms"])

        assert found == {
            "fields": [
                {
                    "field": "Synonyms",
                    "blocks": [
                        {"key": "b.hint", "label": "≈ close"},
                        {"key": "#note", "label": "Note"},
                    ],
                }
            ]
        }

    def test_only_the_scopes_cards_are_read(self):
        (one,) = TemplateMarkOps().blocks("Vocab", ["marked"], ["Synonyms"])["fields"]

        assert [block["key"] for block in one["blocks"]] == ["#note"]

    def test_a_field_with_no_block_is_still_answered(self):
        found = TemplateMarkOps().blocks("Vocab", ["scripted"], ["Synonyms", "Word"])

        assert found == {
            "fields": [
                {"field": "Synonyms", "blocks": []},
                {"field": "Word", "blocks": []},
            ]
        }

    def test_unreadable_templates_offer_nothing(self, unreadable):
        found = TemplateMarkOps().blocks("Vocab", _ALL, ["Synonyms"])

        assert found == {"fields": [{"field": "Synonyms", "blocks": []}]}
