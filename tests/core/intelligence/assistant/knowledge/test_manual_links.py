"""Pages of Anki's manual, as links only, found by EN and VI words."""

from __future__ import annotations

from omnia.core.intelligence.assistant.knowledge import MANUAL_ROOT, AnkiManualLinks
from omnia.core.intelligence.assistant.knowledge.retrieval import Tokenizer


def _links() -> AnkiManualLinks:
    return AnkiManualLinks(Tokenizer())


class TestMatches:
    def test_an_anki_word_leads_to_its_page(self):
        tokenizer = Tokenizer()

        found = _links().matches(
            tokenizer.words("How does FSRS desired retention work?")
        )

        assert found[0].url.endswith("deck-options#fsrs")

    def test_a_vietnamese_word_leads_there_too(self):
        tokenizer = Tokenizer()

        found = _links().matches(tokenizer.words("cách sao lưu bộ thẻ"))

        assert any(link.url.endswith("backups") for link in found)

    def test_a_pair_keyword_needs_both_words(self):
        tokenizer = Tokenizer()

        assert not any(
            link.url.endswith("filtered-decks")
            for link in _links().matches(tokenizer.words("a filtered list"))
        )

    def test_unrelated_words_lead_nowhere(self):
        assert _links().matches(Tokenizer().words("pasta recipe")) == []


class TestTable:
    def test_every_link_is_on_the_manual(self):
        links = _links()

        assert links.links
        assert all(link.url.startswith(MANUAL_ROOT) for link in links.links)
        assert all(links.allows(link.url) for link in links.links)
        assert not links.allows("https://example.com/")

    def test_the_vocabulary_holds_anki_nouns_not_broad_words(self):
        vocabulary = _links().vocabulary()

        assert {"fsrs", "cloze", "ankiweb", "deck+option"} <= vocabulary
        assert not {"hard", "good", "search", "backup"} & vocabulary
