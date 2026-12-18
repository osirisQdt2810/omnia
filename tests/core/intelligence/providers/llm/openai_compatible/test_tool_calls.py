"""Chat with tools on the OpenAI wire (ADR-070): the request, the buffered and streamed answer.

Payloads are the shapes OpenAI documents and llama.cpp (``--jinja``), vLLM and OpenRouter copy:
calls in ``message.tool_calls`` with JSON-text arguments, streamed in pieces by ``index``.
"""

from __future__ import annotations

import json

import pytest

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.llm.chat import (
    ChatMessage,
    ChatTurn,
    ToolCall,
    ToolSpec,
)
from omnia.core.intelligence.providers.llm.contract import StreamChunk
from omnia.core.intelligence.providers.llm.openai_compatible import (
    OpenAICompatibleProvider,
    OpenAIToolWire,
    StreamedToolCalls,
)
from tests.conftest import FakeHttpClient

_SEARCH = ToolSpec(
    "search_notes",
    "Search the learner's notes.",
    {
        "type": "object",
        "properties": {"query": {"type": "string"}},
        "required": ["query"],
    },
)
_MESSAGES = [ChatMessage.system("rules"), ChatMessage.user("how is resilient?")]


def _openai(http: FakeHttpClient) -> OpenAICompatibleProvider:
    return OpenAICompatibleProvider(api_key="k", model="qwen3-4b", http=http)


def _sse(*events: object) -> bytes:
    lines: list[str] = []
    for event in events:
        lines += [f"data: {json.dumps(event)}", ""]
    lines += ["data: [DONE]", ""]
    return "\n".join(lines).encode()


_CALL_RESPONSE = {
    "choices": [
        {
            "message": {
                "role": "assistant",
                "content": None,
                "tool_calls": [
                    {
                        "id": "call_a",
                        "type": "function",
                        "function": {
                            "name": "search_notes",
                            "arguments": '{"query": "resilient"}',
                        },
                    },
                    {
                        "id": "call_b",
                        "type": "function",
                        "function": {"name": "list_decks", "arguments": "{}"},
                    },
                ],
            },
            "finish_reason": "tool_calls",
        }
    ],
    "usage": {"prompt_tokens": 120, "completion_tokens": 30, "total_tokens": 150},
}


class TestTheRequest:
    def test_tools_and_messages_go_out_in_the_openai_shape(self):
        http = FakeHttpClient(json={"choices": [{"message": {"content": "ok"}}]})

        _openai(http).chat_with_tools(_MESSAGES, [_SEARCH], temperature=0.2)

        [(_kind, url, payload, _headers)] = http.calls
        assert url.endswith("/chat/completions")
        assert payload["tools"] == [
            {
                "type": "function",
                "function": {
                    "name": "search_notes",
                    "description": "Search the learner's notes.",
                    "parameters": _SEARCH.parameters,
                },
            }
        ]
        assert payload["messages"] == [
            {"role": "system", "content": "rules"},
            {"role": "user", "content": "how is resilient?"},
        ]
        assert payload["temperature"] == 0.2

    def test_no_tools_means_no_tools_key(self):
        http = FakeHttpClient(json={"choices": [{"message": {"content": "ok"}}]})

        _openai(http).chat_with_tools(_MESSAGES, [])

        assert "tools" not in http.calls[0][2]

    def test_earlier_calls_and_their_results_are_sent_back(self):
        call = ToolCall.parse("call_a", "search_notes", '{"query": "x"}')
        history = [
            *_MESSAGES,
            ChatMessage.assistant("", (call,)),
            ChatMessage.tool(call, "found 1 note"),
        ]

        wire = OpenAIToolWire.messages(history)

        assert wire[2] == {
            "role": "assistant",
            "content": "",
            "tool_calls": [
                {
                    "id": "call_a",
                    "type": "function",
                    "function": {"name": "search_notes", "arguments": '{"query": "x"}'},
                }
            ],
        }
        assert wire[3] == {
            "role": "tool",
            "tool_call_id": "call_a",
            "content": "found 1 note",
        }


class TestABufferedAnswer:
    def test_parallel_calls_are_read_in_order_with_their_usage(self):
        turn = _openai(FakeHttpClient(json=_CALL_RESPONSE)).chat_with_tools(
            _MESSAGES, [_SEARCH]
        )

        assert [(c.id, c.name, dict(c.arguments)) for c in turn.tool_calls] == [
            ("call_a", "search_notes", {"query": "resilient"}),
            ("call_b", "list_decks", {}),
        ]
        assert turn.text == "" and turn.usage == {"in": 120, "out": 30, "total": 150}

    def test_a_plain_answer_has_text_and_no_calls(self):
        resp = {"choices": [{"message": {"content": "Memory Stages ... [S1]"}}]}

        turn = _openai(FakeHttpClient(json=resp)).chat_with_tools(_MESSAGES, [_SEARCH])

        assert turn == ChatTurn("Memory Stages ... [S1]", (), None)

    def test_malformed_arguments_come_back_as_a_call_with_an_error(self):
        resp = {
            "choices": [
                {
                    "message": {
                        "tool_calls": [
                            {
                                "id": "c",
                                "function": {"name": "get_note", "arguments": "{nope"},
                            }
                        ]
                    }
                }
            ]
        }

        [call] = (
            _openai(FakeHttpClient(json=resp)).chat_with_tools(_MESSAGES, []).tool_calls
        )

        assert call.name == "get_note" and "not valid JSON" in call.error

    def test_a_reply_that_is_not_a_completion_raises(self):
        with pytest.raises(ProviderError, match="Unexpected chat response shape"):
            _openai(FakeHttpClient(json={"detail": "nope"})).chat_with_tools(
                _MESSAGES, []
            )


class TestAStreamedAnswer:
    def test_text_streams_then_the_turn_carries_the_joined_calls(self):
        body = _sse(
            {"choices": [{"delta": {"content": "Let me look. "}}]},
            {
                "choices": [
                    {
                        "delta": {
                            "tool_calls": [
                                {
                                    "index": 0,
                                    "id": "call_a",
                                    "type": "function",
                                    "function": {
                                        "name": "search_notes",
                                        "arguments": "",
                                    },
                                }
                            ]
                        }
                    }
                ]
            },
            {
                "choices": [
                    {
                        "delta": {
                            "tool_calls": [
                                {"index": 0, "function": {"arguments": '{"query": '}}
                            ]
                        }
                    }
                ]
            },
            {
                "choices": [
                    {
                        "delta": {
                            "tool_calls": [
                                {"index": 0, "function": {"arguments": '"resilient"}'}}
                            ]
                        }
                    }
                ]
            },
            {
                "choices": [],
                "usage": {
                    "prompt_tokens": 9,
                    "completion_tokens": 3,
                    "total_tokens": 12,
                },
            },
        )
        http = FakeHttpClient(data=body)

        items = list(_openai(http).stream_chat_with_tools(_MESSAGES, [_SEARCH]))

        assert items[0] == StreamChunk(text="Let me look. ")
        turn = items[-1]
        assert isinstance(turn, ChatTurn)
        assert turn.text == "Let me look. "
        assert [(c.name, dict(c.arguments)) for c in turn.tool_calls] == [
            ("search_notes", {"query": "resilient"})
        ]
        assert turn.usage == {"in": 9, "out": 3, "total": 12}
        assert http.calls[0][2]["stream"] is True

    def test_a_server_that_ignores_stream_still_gives_its_calls(self):
        http = FakeHttpClient(data=json.dumps(_CALL_RESPONSE).encode())

        items = list(_openai(http).stream_chat_with_tools(_MESSAGES, [_SEARCH]))

        assert [c.name for c in items[-1].tool_calls] == ["search_notes", "list_decks"]

    def test_an_empty_body_is_asked_again_buffered(self):
        def responder(method, url, payload, headers):
            if method == "post_json_lines":
                return b""
            return {"choices": [{"message": {"content": "whole"}}]}

        http = FakeHttpClient(responder=responder)

        items = list(_openai(http).stream_chat_with_tools(_MESSAGES, []))

        assert items == [StreamChunk(text="whole"), ChatTurn("whole", (), None)]


class TestStreamedToolCalls:
    def test_a_name_repeated_on_every_delta_is_never_doubled(self):
        # A non-compliant server resends the whole name on each delta instead of only the
        # first; "+=" would corrupt it into "search_notessearch_notes".
        joined = StreamedToolCalls()
        joined.add({"tool_calls": [{"index": 0, "function": {"name": "search_notes"}}]})
        joined.add({"tool_calls": [{"index": 0, "function": {"name": "search_notes"}}]})

        assert [c.name for c in joined.calls()] == ["search_notes"]

    def test_a_string_index_still_keys_its_own_slot_across_chunks(self):
        # ``index`` is documented as a number, but a server sending it as text must not fall
        # back to its position in the chunk: two parallel calls, each the first (and only)
        # piece of its own chunk, would otherwise both land in slot 0 and merge into one.
        joined = StreamedToolCalls()
        joined.add(
            {"tool_calls": [{"index": "0", "function": {"name": "search_notes"}}]}
        )
        joined.add({"tool_calls": [{"index": "1", "function": {"name": "list_decks"}}]})

        assert [c.name for c in joined.calls()] == ["search_notes", "list_decks"]
