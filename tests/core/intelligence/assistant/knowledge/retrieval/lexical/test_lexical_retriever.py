"""BM25 over passages: one hit per section, and the right sections on the shipped guides."""

from __future__ import annotations

from omnia.core.intelligence.assistant.knowledge import GuideSource
from omnia.core.intelligence.assistant.knowledge.retrieval import (
    LexicalRetriever,
    Tokenizer,
)
from tests.core.intelligence.assistant.corpus import shipped_knowledge, write_guides


def _retriever(tmp_path) -> LexicalRetriever:
    return LexicalRetriever(GuideSource(write_guides(tmp_path)).passages(), Tokenizer())


class TestSearch:
    def test_the_section_that_holds_the_words_comes_first(self, tmp_path):
        hits = _retriever(tmp_path).search("question timer pause", k=3)

        assert hits[0].passage.ref.title in ("Watch out", "Lưu ý")
        assert hits[0].passage.ref.key == "auto-flip"

    def test_each_section_is_found_once_whatever_its_languages(self, tmp_path):
        hits = _retriever(tmp_path).search("Auto Flip", k=10)
        sections = [(h.passage.ref.path, h.passage.ref.section) for h in hits]

        assert len(sections) == len(set(sections))

    def test_a_vietnamese_question_finds_an_english_only_page(self, tmp_path):
        hits = _retriever(tmp_path).search("Overdue Guard có tác dụng gì?", k=1)

        assert hits[0].passage.ref.key == "overdue-guard"

    def test_k_bounds_the_hits(self, tmp_path):
        assert len(_retriever(tmp_path).search("Auto Flip Good", k=1)) == 1
        assert _retriever(tmp_path).search("Auto Flip", k=0) == []

    def test_nothing_is_found_for_words_no_guide_uses(self, tmp_path):
        assert _retriever(tmp_path).search("pasta recipe", k=3) == []


class TestTheShippedGuides:
    def test_memory_stages_with_auto_flip_finds_the_timer_section(self):
        hits = shipped_knowledge().search(
            "What happens if I use Memory Stages together with Auto Flip?", k=3
        )

        keys = [hit.passage.ref.key for hit in hits]
        assert set(keys) & {"memory-stages", "auto-flip"}, keys
        assert any(
            "timer" in hit.passage.text.lower() or "turn" in hit.passage.text.lower()
            for hit in hits
            if hit.passage.ref.key in ("memory-stages", "auto-flip")
        )

    def test_a_vietnamese_question_finds_the_sync_guide(self):
        hits = shipped_knowledge().search("Làm sao để đồng bộ giữa hai máy?", k=3)

        assert "sync" in [hit.passage.ref.key for hit in hits]
