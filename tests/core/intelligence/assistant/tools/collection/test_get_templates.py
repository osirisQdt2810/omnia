"""``get_templates`` over the stub collection (``tools/collection/get_templates.py``)."""

from __future__ import annotations

from omnia.core.intelligence.assistant.tools.collection import GetTemplatesTool
from tests.core.intelligence.assistant.tools.rig import collection, ledger


class TestGetTemplates:
    def test_a_card_template_name_reads_that_cards_sides(self):
        book = ledger(first=4)

        result = GetTemplatesTool(book, collection()).run({"note_type": "mean2word"})

        titles = [c.ref.title for c in book.cited("template")]
        assert titles[:2] == ["mean2word › Front", "mean2word › Back"]
        assert "{{type:Word}}" in result.content
        assert result.sources[0] == "S4"

    def test_a_note_type_reads_every_card_and_its_styling_when_there_is_room(self):
        book = ledger()

        GetTemplatesTool(book, collection()).run({"note_type": "vocabulary plus"})

        titles = [c.ref.title for c in book.cited("template")]
        assert "word2mean › Front" in titles and "mean2word › Back" in titles

    def test_a_template_source_opens_exactly_what_was_read(self):
        book = ledger()

        GetTemplatesTool(book, collection()).run({"note_type": "Basic"})

        [front, *_rest] = book.cited("template")
        assert front.text == "{{Front}}"
        assert book.support()[front.marker] == ["{{Front}}"]

    def test_an_unknown_note_type_names_the_ones_there_are(self):
        result = GetTemplatesTool(ledger(), collection()).run({"note_type": "Klingon"})

        assert result.error and '"Basic"' in result.content
