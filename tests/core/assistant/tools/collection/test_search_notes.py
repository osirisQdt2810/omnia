"""``search_notes`` over the stub collection (``tools/collection/search_notes.py``)."""

from __future__ import annotations

from omnia.core.assistant.tools.collection import SearchNotesTool
from tests.core.assistant.collection.stub_view import StubView
from tests.core.assistant.tools.rig import collection, ledger


class TestSearchNotes:
    def test_a_word_finds_its_note_with_fields_and_schedules(self):
        book = ledger(first=6)

        result = SearchNotesTool(book, collection()).run({"query": "resilient"})

        assert result.content.startswith("1 notes match; showing 1.")
        assert "Word: resilient" in result.content
        assert 'Card "mean2word" (deck "English::Vocabulary"): review' in result.content
        assert "overdue by 2 days" in result.content
        [note] = book.cited("note")
        assert note.marker == "S6" and note.ref.path == "603"

    def test_a_deck_argument_narrows_the_search_by_its_resolved_name(self):
        view = StubView()

        SearchNotesTool(ledger(), collection(view=view)).run(
            {"query": "cat", "deck": "spanish verbs"}
        )

        [find] = [c for c in view.calls if c.startswith("find ")]
        assert find == ('find (cat) (deck:"Spanish Verbs" or deck:"Spanish Verbs::*")')

    def test_a_search_anki_cannot_read_comes_back_with_why(self):
        result = SearchNotesTool(ledger(), collection()).run({"query": "(broken"})

        assert result.error
        assert "Anki could not read that search: unbalanced" in result.content

    def test_no_match_says_how_to_try_again(self):
        result = SearchNotesTool(ledger(), collection()).run({"query": "zzzz"})

        assert not result.error and "No note matches" in result.content

    def test_the_limit_is_kept_within_ten(self):
        view = StubView()

        SearchNotesTool(ledger(), collection(view=view)).run(
            {"query": "e", "limit": 50}
        )

        assert len([c for c in view.calls if c.startswith("details")]) == 1

    def test_a_word_in_single_quotes_is_searched_in_ankis_quotes(self):
        view = StubView()

        SearchNotesTool(ledger(), collection(view=view)).run({"query": "'resilient'"})

        assert 'find "resilient"' in view.calls

    def test_a_field_that_finds_nothing_is_searched_again_over_every_field(self):
        result = SearchNotesTool(ledger(), collection()).run(
            {"query": "Front:resilient"}
        )

        assert result.content.startswith(
            "No note matched Front:resilient; the same words"
        )
        assert "Word: resilient" in result.content

    def test_ankis_own_keywords_are_never_unscoped(self):
        view = StubView()

        SearchNotesTool(ledger(), collection(view=view)).run({"query": "tag:zzz"})

        assert [c for c in view.calls if c.startswith("find")] == ["find tag:zzz"]
