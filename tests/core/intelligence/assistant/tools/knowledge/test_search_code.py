"""``search_code`` over Omnia's own code (``tools/knowledge/search_code.py``)."""

from __future__ import annotations

from omnia.core.intelligence.assistant.tools.knowledge import SearchCodeTool
from tests.core.intelligence.assistant.corpus import shipped_service
from tests.core.intelligence.assistant.tools.rig import ledger


class TestSearchCode:
    def test_the_grading_order_is_found_in_the_ease_pipeline_and_shown_as_read(self):
        service = shipped_service(code=True)
        book = ledger(service.knowledge)

        result = SearchCodeTool(
            book, service.knowledge, topics=service.grounding.topics
        ).run({"query": "grading order of the ease transformers"})

        cited = book.cited("code")
        assert cited and result.sources
        assert any("reviewer" in c.ref.path for c in cited), [c.ref.path for c in cited]
        for citation in cited:
            assert len(citation.text) <= SearchCodeTool.CUT
            assert book.support()[citation.marker] == [citation.text]
