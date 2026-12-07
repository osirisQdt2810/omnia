"""Which tools a question's agent is offered (``tools/toolbox.py``, ADR-070)."""

from __future__ import annotations

import pytest

from omnia.core.intelligence.assistant.agent import Tool, ToolResult
from omnia.core.intelligence.assistant.tools import CARDS, DECKS, NONE, AssistantToolbox
from tests.core.intelligence.assistant.corpus import shipped_knowledge
from tests.core.intelligence.assistant.tools.rig import collection, ledger


def _names(**kwargs) -> tuple[str, ...]:
    toolbox = AssistantToolbox(shipped_knowledge())
    return toolbox.registry(ledger(), language="en", **kwargs).names


class TestWhatIsOffered:
    def test_without_the_collection_only_omnias_own_knowledge(self):
        assert _names(collection=None) == ("search_guides", "search_code")

    def test_a_shared_collection_adds_decks_and_templates(self):
        assert _names(collection=collection(include_cards=False)) == (
            "search_guides",
            "search_code",
            "list_decks",
            "deck_stats",
            "get_templates",
        )

    def test_reading_cards_adds_the_note_tools(self):
        names = _names(collection=collection(include_cards=True))

        assert names[-2:] == ("search_notes", "get_note")

    @pytest.mark.parametrize(
        "shared,cards,reach",
        [(False, False, NONE), (True, False, DECKS), (True, True, CARDS)],
    )
    def test_the_reach_names_what_the_rules_say_the_tools_read(
        self, shared, cards, reach
    ):
        context = collection(include_cards=cards) if shared else None

        assert AssistantToolbox.reach(context) == reach


class TestEveryToolOnlyReads:
    def test_every_tool_offered_is_read_only(self):
        registry = AssistantToolbox(shipped_knowledge()).registry(
            ledger(), collection=collection(), language="en"
        )

        assert registry.read_only is True
        assert all(registry.get(name).read_only for name in registry.names)

    def test_the_registry_refuses_a_tool_that_writes(self):
        class _Deleter(Tool):
            name = "delete_note"
            read_only = False

            def run(self, arguments):
                return ToolResult("deleted")

        registry = AssistantToolbox(shipped_knowledge()).registry(
            ledger(), collection=collection(), language="en"
        )

        with pytest.raises(ValueError, match="not read-only"):
            registry.register(_Deleter())
