"""``search_notes`` over the stub collection (``tools/collection/search_notes.py``)."""

from __future__ import annotations

from omnia.core.intelligence.assistant.tools.collection import (
    GetNoteTool,
    SearchNotesTool,
)
from tests.core.intelligence.assistant.collection.stub_view import StubView
from tests.core.intelligence.assistant.tools.rig import collection, ledger


class TestSearchNotes:
    def test_a_word_finds_its_note_with_fields_and_schedules(self):
        book = ledger(first=6)

        result = SearchNotesTool(book, collection()).run({"query": "resilient"})

        assert result.content.startswith("1 note matches; showing 1.")
        assert "Word: resilient" in result.content
        assert 'Card "mean2word" (deck "English::Vocabulary"): review' in result.content
        assert "overdue by 2 days" in result.content
        [note] = book.cited("note")
        assert note.marker == "S6" and note.ref.path == "603"

    def test_the_note_id_is_in_the_body_so_get_note_is_reachable(self):
        # search_notes's own source title never carries the id (only "Note: resilient
        # (Vocabulary Plus)") — the model can only call get_note if the body itself says
        # the id (BLOCKING 1, PR #269 review). One shared ledger, as the agent would use.
        book = ledger()
        found = collection()

        search = SearchNotesTool(book, found).run({"query": "resilient"})

        assert "Note 603" in search.content
        read = GetNoteTool(book, found).run({"note_id": 603})
        assert not read.error
        assert "Example: Children are resilient." in read.content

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

    def test_more_than_one_note_is_plural(self):
        view = StubView()

        result = SearchNotesTool(ledger(), collection(view=view)).run({"query": "e"})

        assert result.content.startswith("2 notes match")

    def test_a_match_with_no_displayable_text_has_no_dangling_cite_line(self):
        # Every field strips to nothing (a bare tag, no media): total > 0 but no passage —
        # the trailer used to read "...as ." with nothing to cite.
        view = StubView()
        view.note_table[999] = ("Basic", 1, {"Front": "<br>"})

        result = SearchNotesTool(ledger(), collection(view=view)).run({"query": "br"})

        assert result.content == "1 note matches; showing 0."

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

    def test_an_apostrophe_inside_a_word_is_never_mistaken_for_a_quote(self):
        view = StubView()

        SearchNotesTool(ledger(), collection(view=view)).run(
            {"query": "don't worry it's fine"}
        )

        assert [c for c in view.calls if c.startswith("find")] == [
            "find don't worry it's fine"
        ]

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
