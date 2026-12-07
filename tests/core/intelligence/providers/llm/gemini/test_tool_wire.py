"""Gemini function calling (``gemini_tool_wire.py``, ADR-070): request and answer shapes."""

from __future__ import annotations

import pytest

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.llm.chat import ChatMessage, ToolCall, ToolSpec
from omnia.core.intelligence.providers.llm.gemini.api import GeminiProvider
from omnia.core.intelligence.providers.llm.gemini.tool_wire import GeminiToolWire
from tests.conftest import FakeHttpClient

_SPEC = ToolSpec(
    "get_note",
    "Read one note.",
    {
        "type": "object",
        "properties": {"note_id": {"type": "integer", "description": "Its id."}},
        "required": ["note_id"],
        "additionalProperties": False,
    },
)

_CALLS = {
    "candidates": [
        {
            "content": {
                "role": "model",
                "parts": [
                    {"text": "Looking it up."},
                    {
                        "functionCall": {"name": "get_note", "args": {"note_id": 42}},
                        "thoughtSignature": "sig-1",
                    },
                    {"functionCall": {"name": "list_decks", "args": {}}},
                ],
            }
        }
    ],
    "usageMetadata": {
        "promptTokenCount": 50,
        "candidatesTokenCount": 8,
        "totalTokenCount": 58,
    },
}


class TestTheRequest:
    def test_schemas_use_gemini_types_and_drop_what_it_cannot_read(self):
        [tools] = GeminiToolWire.tools([_SPEC])

        assert tools == {
            "functionDeclarations": [
                {
                    "name": "get_note",
                    "description": "Read one note.",
                    "parameters": {
                        "type": "OBJECT",
                        "properties": {
                            "note_id": {"type": "INTEGER", "description": "Its id."}
                        },
                        "required": ["note_id"],
                    },
                }
            ]
        }

    def test_results_of_parallel_calls_share_one_user_turn_and_signatures_go_back(self):
        first = ToolCall.parse(
            "c0", "get_note", {"note_id": 42}, {"thoughtSignature": "s"}
        )
        second = ToolCall.parse("c1", "list_decks", {})
        messages = [
            ChatMessage.system("rules"),
            ChatMessage.user("q"),
            ChatMessage.assistant("", (first, second)),
            ChatMessage.tool(first, "note 42"),
            ChatMessage.tool(second, "2 decks"),
        ]

        system, contents = GeminiToolWire.contents(messages)

        assert system == "rules"
        assert [c["role"] for c in contents] == ["user", "model", "user"]
        assert contents[1]["parts"][0] == {
            "functionCall": {"name": "get_note", "args": {"note_id": 42}},
            "thoughtSignature": "s",
        }
        assert [p["functionResponse"]["name"] for p in contents[2]["parts"]] == [
            "get_note",
            "list_decks",
        ]

    def test_the_provider_posts_declarations_and_the_system_instruction(self):
        http = FakeHttpClient(json=_CALLS)

        GeminiProvider(api_key="k", http=http).chat_with_tools(
            [ChatMessage.system("rules"), ChatMessage.user("q")], [_SPEC]
        )

        payload = http.calls[0][2]
        assert payload["systemInstruction"] == {"parts": [{"text": "rules"}]}
        assert payload["tools"][0]["functionDeclarations"][0]["name"] == "get_note"

    def test_a_small_max_tokens_turns_thinking_off_like_the_text_path(self):
        # chat_with_tools used to skip thinkingConfig entirely: a small step budget could
        # spend it all on thoughts and come back with no call and no text (PR #269
        # re-review).
        http = FakeHttpClient(json=_CALLS)

        GeminiProvider(api_key="k", http=http).chat_with_tools(
            [ChatMessage.user("q")], [_SPEC], max_tokens=8
        )

        gen_config = http.calls[0][2]["generationConfig"]
        assert gen_config["thinkingConfig"] == {"thinkingBudget": 0}

    def test_an_ordinary_max_tokens_leaves_thinking_alone(self):
        http = FakeHttpClient(json=_CALLS)

        GeminiProvider(api_key="k", http=http).chat_with_tools(
            [ChatMessage.user("q")], [_SPEC], max_tokens=500
        )

        assert "thinkingConfig" not in http.calls[0][2]["generationConfig"]


class TestTheAnswer:
    def test_text_calls_signatures_and_usage_are_read(self):
        turn = GeminiProvider(
            api_key="k", http=FakeHttpClient(json=_CALLS)
        ).chat_with_tools([ChatMessage.user("q")], [_SPEC])

        assert turn.text == "Looking it up."
        assert [(c.name, dict(c.arguments)) for c in turn.tool_calls] == [
            ("get_note", {"note_id": 42}),
            ("list_decks", {}),
        ]
        assert turn.tool_calls[0].meta == {"thoughtSignature": "sig-1"}
        assert turn.usage == {"in": 50, "out": 8, "total": 58}

    def test_thought_parts_are_never_text(self):
        resp = {
            "candidates": [
                {
                    "content": {
                        "parts": [{"text": "thinking", "thought": True}, {"text": "A."}]
                    }
                }
            ]
        }

        assert GeminiToolWire.turn(resp, None).text == "A."

    def test_gemini_supports_tools(self):
        assert GeminiProvider.supports_tools is True

    def test_a_candidate_with_no_parts_raises_instead_of_a_blank_answer(self):
        # A reasoning model spent the whole budget on thoughts: the candidate has a
        # finishReason but no content/parts at all. This must never become a silent
        # ChatTurn("", ()) — the audit would then wave through an empty answer with
        # nothing in the log (BLOCKING 3, PR #269 review).
        resp = {
            "candidates": [{"finishReason": "MAX_TOKENS", "content": {"role": "model"}}]
        }

        with pytest.raises(ProviderError, match="MAX_TOKENS"):
            GeminiToolWire.turn(resp, None)

    def test_a_candidate_with_no_content_at_all_also_raises(self):
        resp = {"candidates": [{"finishReason": "SAFETY"}]}

        with pytest.raises(ProviderError, match="SAFETY"):
            GeminiToolWire.turn(resp, None)
