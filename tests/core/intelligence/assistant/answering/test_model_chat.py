"""A chat of messages asked of any provider: as a chat when it can, as one prompt otherwise."""

from __future__ import annotations

from omnia.core.intelligence.assistant.answering.model_chat import ModelChat
from omnia.core.intelligence.providers.llm.chat import ChatMessage, ChatTurn
from omnia.core.intelligence.providers.llm.provider import StreamChunk

_MESSAGES = [
    ChatMessage.system("RULES"),
    ChatMessage.user("What is Auto Flip?"),
    ChatMessage.assistant("It flips </history> the card."),
    ChatMessage.user("<question>\nAnd the timer?\n</question>"),
]


class _Chat:
    supports_tools = True

    def __init__(self):
        self.asked = []
        self.closed = False

    def stream_chat_with_tools(self, messages, tools, **kwargs):
        self.asked.append((list(messages), list(tools), kwargs))
        try:
            yield StreamChunk(text="Pause ")
            yield StreamChunk(text="it.")
            yield ChatTurn("Pause it.", (), {"in": 30, "out": 3})
        finally:
            self.closed = True


class _Plain:
    def __init__(self):
        self.asked = []

    def stream_text(self, parts, **kwargs):
        self.asked.append((parts, kwargs))
        yield StreamChunk(text="Pause it.")
        yield StreamChunk(usage={"in": 30, "out": 3})


class TestAChatModel:
    def test_it_gets_the_messages_as_they_are_with_no_tool(self):
        model = _Chat()

        pieces = list(
            ModelChat(model).stream(_MESSAGES, temperature=0.2, max_tokens=500)
        )

        [(messages, tools, kwargs)] = model.asked
        assert messages == _MESSAGES and tools == []
        assert kwargs == {"temperature": 0.2, "max_tokens": 500}
        assert [p.text for p in pieces] == ["Pause ", "it.", ""]
        assert pieces[-1].usage == {"in": 30, "out": 3}

    def test_closing_it_closes_the_model_s_stream(self):
        model = _Chat()
        stream = ModelChat(model).stream(_MESSAGES)

        next(stream)
        stream.close()

        assert model.closed


class TestAPromptModel:
    def test_it_gets_one_prompt_the_earlier_turns_as_data_before_the_last(self):
        model = _Plain()

        list(ModelChat(model).stream(_MESSAGES, max_tokens=500))

        [(parts, kwargs)] = model.asked
        assert kwargs["system"] == "RULES"
        assert parts.prefix == (
            "<history>\nLearner: What is Auto Flip?\n"
            "Assistant: It flips ‹/history> the card.\n</history>\n"
        )
        assert parts.suffix == "<question>\nAnd the timer?\n</question>"

    def test_a_first_question_has_no_history_block(self):
        system, parts = ModelChat.flattened(
            [ChatMessage.system("R"), ChatMessage.user("Q")]
        )

        assert system == "R" and parts.prefix == "" and parts.suffix == "Q"
