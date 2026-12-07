"""``deck_stats`` over the stub collection (``tools/collection/deck_stats.py``)."""

from __future__ import annotations

from omnia.core.intelligence.assistant.tools.collection import DeckStatsTool
from tests.core.intelligence.assistant.collection.stub_view import StubView
from tests.core.intelligence.assistant.tools.rig import collection, ledger


class TestDeckStats:
    def test_a_deck_is_found_however_it_is_written_and_counts_its_subdecks(self):
        view = StubView()
        book = ledger(first=3)

        result = DeckStatsTool(book, collection(view=view)).run(
            {"deck": "longman picture"}
        )

        assert result.sources == ("S3",)
        assert 'Deck "Longman Picture" and its 1 subdecks' in result.content
        assert "Today: 10 new, 3 learning, 45 review due" in result.content
        assert "7 suspended" in result.content
        assert "states [10, 11]" in view.calls
        assert "Review retention, last 30 days: 91% (455 of 500" in result.content
        assert 'Options preset "Longman": 20 new a day' in result.content
        assert "FSRS on" in result.content

    def test_its_source_is_keyed_by_the_deck_so_its_chip_can_browse_it(self):
        book = ledger()

        DeckStatsTool(book, collection()).run({"deck": "Spanish Verbs"})

        [citation] = book.cited("deck")
        assert citation.ref.key == "Spanish Verbs"

    def test_an_unknown_deck_is_an_error_the_model_can_act_on(self):
        result = DeckStatsTool(ledger(), collection()).run({"deck": "Klingon"})

        assert result.error and "call list_decks" in result.content

    def test_a_deck_without_reviews_says_so(self):
        view = StubView(retention=(0, 0))

        result = DeckStatsTool(ledger(), collection(view=view)).run({"deck": "Default"})

        assert "no review answers" in result.content
