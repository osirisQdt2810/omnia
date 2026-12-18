"""The vendor-neutral shapes of a chat with tools (``core/intelligence/providers/llm/chat.py``, ADR-070)."""

from __future__ import annotations

import pytest

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.llm.chat import ChatMessage, ChatTurn, ToolCall
from omnia.core.intelligence.providers.llm.contract import StreamChunk
from tests.conftest import FakeLLMProvider


class TestToolCallParse:
    def test_json_text_becomes_its_object(self):
        call = ToolCall.parse("c1", "search_notes", '{"query": "resilient"}')

        assert call.arguments == {"query": "resilient"} and call.error == ""

    def test_an_object_already_is_kept_and_written_back_as_json(self):
        call = ToolCall.parse("c1", "get_note", {"note_id": 7})

        assert call.arguments == {"note_id": 7}
        assert call.raw_arguments == '{"note_id": 7}'

    def test_empty_arguments_are_an_empty_object(self):
        assert ToolCall.parse("c1", "list_decks", "").arguments == {}

    @pytest.mark.parametrize(
        "raw,said",
        [('{"query": ', "not valid JSON"), ('["a"]', "must be a JSON object")],
    )
    def test_malformed_arguments_say_why_instead_of_raising(self, raw, said):
        call = ToolCall.parse("c1", "search_notes", raw)

        assert said in call.error and call.arguments == {}
        assert call.raw_arguments == raw


class TestChatMessage:
    def test_a_tool_result_answers_its_call_by_id_and_name(self):
        call = ToolCall("c9", "list_decks")

        message = ChatMessage.tool(call, "3 decks")

        assert (message.role, message.tool_call_id, message.name) == (
            "tool",
            "c9",
            "list_decks",
        )


class TestTheBaseRefusesTools:
    def test_a_provider_that_did_not_opt_in_cannot_call_tools(self):
        provider = FakeLLMProvider()

        assert provider.supports_tools is False
        with pytest.raises(ProviderError, match="cannot call tools"):
            provider.chat_with_tools([ChatMessage.user("hi")], [])

    def test_the_default_stream_yields_the_buffered_turn_text_then_the_turn(self):
        class _Buffered(FakeLLMProvider):
            supports_tools = True

            def chat_with_tools(self, messages, tools, **kwargs):
                return ChatTurn("an answer", (), {"in": 3, "out": 2})

        items = list(_Buffered().stream_chat_with_tools([ChatMessage.user("q")], []))

        assert items == [
            StreamChunk(text="an answer"),
            ChatTurn("an answer", (), {"in": 3, "out": 2}),
        ]
