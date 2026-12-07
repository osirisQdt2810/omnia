"""``search_guides`` over the shipped guides (``tools/knowledge/search_guides.py``)."""

from __future__ import annotations

from omnia.core.intelligence.assistant.tools.knowledge import SearchGuidesTool
from tests.core.intelligence.assistant.corpus import shipped_service
from tests.core.intelligence.assistant.tools.rig import ledger


def _tool(book, language="en") -> SearchGuidesTool:
    service = shipped_service()
    return SearchGuidesTool(
        book,
        service.knowledge,
        topics=service.grounding.topics,
        language=language,
    )


class TestSearchGuides:
    def test_a_named_feature_s_guide_comes_back_as_cited_sources(self):
        book = ledger(shipped_service().knowledge, first=5)

        result = _tool(book).run({"query": "Memory Stages with Auto Flip"})

        keys = [c.ref.key for c in book.allowed().values()]
        assert "memory-stages" in keys and "auto-flip" in keys
        assert result.sources[0] == "S5"
        assert '<source id="S5" kind="guide"' in result.content

    def test_a_guide_citation_is_checked_against_its_whole_section(self):
        knowledge = shipped_service().knowledge
        book = ledger(knowledge)

        _tool(book).run({"query": "Overdue Guard"})

        marker, citation = next(iter(book.allowed().items()))
        section = [p.text for p in knowledge.section(citation.ref)]
        assert book.support()[marker] == section and citation.text == ""

    def test_a_vietnamese_answer_reads_the_vietnamese_page(self):
        book = ledger(shipped_service().knowledge)

        _tool(book, language="vi").run({"query": "Auto Flip"})

        assert "vi" in {c.language for c in book.allowed().values()}

    def test_the_label_names_the_query(self):
        label = _tool(ledger()).label({"query": "Memory Stages"})

        assert str(label) == "Reading the guides on Memory Stages…"
        assert label.vi == "Đang đọc hướng dẫn về Memory Stages…"
