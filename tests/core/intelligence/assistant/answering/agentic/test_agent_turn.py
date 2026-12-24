"""The agent's answer inside the guarded workflow (``answering/agentic/agent_turn.py``, ADR-070).

A tiny corpus (Auto Flip, Overdue Guard) and scripted tool-calling providers: what streams, what
the page is told while tools run, what the audit keeps, and what happens when a provider that
says it can call tools refuses them.
"""

from __future__ import annotations

from typing import Any, Optional

import pytest

from omnia.core.intelligence.assistant import (
    READY,
    AssistantService,
    Begin,
    Chunk,
    Final,
    ModelPick,
    ReplyKind,
    Step,
)
from omnia.core.intelligence.assistant.agent import AgentPolicy
from omnia.core.intelligence.assistant.answering.agentic import agent_turn as agentic
from omnia.core.intelligence.assistant.answering.prompting import ContextBudget, Turn
from omnia.core.intelligence.assistant.collection import (
    CollectionContext,
    CollectionIndex,
)
from omnia.core.intelligence.assistant.knowledge.retrieval import Tokenizer
from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.llm import ContextWindow
from omnia.core.intelligence.providers.llm.chat import ChatTurn, ToolCall
from omnia.core.intelligence.providers.llm.provider import StreamChunk
from tests.core.intelligence.assistant.collection.stub_view import (
    RESILIENT,
    StubRepo,
    StubView,
)
from tests.core.intelligence.assistant.corpus import write_guides

_GOOD = "The question timer starts when the question appears. Pause it with Ctrl+J."


class _Agent:
    """A tool-calling provider: each call answers with the next turn (text streamed first).

    A plain chat (no tools offered: the one-call answer) answers ``plain``, when given; asked
    to rewrite a follow-up as a search query, it writes ``query``.
    """

    supports_tools = True

    def __init__(
        self,
        *turns: Any,
        plain: Optional[list[str]] = None,
        window: Optional[ContextWindow] = None,
        query: str = "Auto Flip question timer",
    ) -> None:
        self.turns = list(turns)
        self.query = query
        self.rewrites: list[list[Any]] = []
        self.chats: list[dict[str, Any]] = []
        self.streams: list[dict[str, Any]] = []
        self.closed = 0
        self._plain = plain or []
        self._window = window

    def context_window(self, model=""):
        return self._window

    def stream_chat_with_tools(self, messages, tools, **kwargs):
        if messages[0].content.startswith("You rewrite"):
            self.rewrites.append(list(messages))
            yield StreamChunk(text=self.query)
            yield ChatTurn(self.query)
            return
        if not tools and self._plain:
            self.streams.append({"messages": list(messages), **kwargs})
            for piece in self._plain:
                yield StreamChunk(text=piece)
            yield ChatTurn("".join(self._plain), (), {"in": 10, "out": 2})
            return
        self.chats.append(
            {
                "messages": list(messages),
                "tools": [t.name for t in tools],
                "max_tokens": kwargs.get("max_tokens"),
            }
        )
        turn = self.turns.pop(0)
        try:
            if isinstance(turn, Exception):
                raise turn
            if callable(turn):
                turn = turn(messages)
            for piece in turn.text.split(" "):
                yield StreamChunk(text=piece + " ")
            yield turn
        finally:
            self.closed += 1


class _Hub:
    def __init__(self, provider):
        self.provider = provider

    def llm(self, **_kwargs):
        return self.provider


class _Chooser:
    def pick(self):
        return ModelPick("", False, READY, "omnia-infer", "qwen3-4b")


class _AutoFlip:
    name = "Auto Flip"
    group = "Reviewing"
    description = "Auto-advance question -> answer -> grade."
    guide = "auto-flip"
    ai_needs = ()


def _service(tmp_path, provider, hub=None) -> AssistantService:
    return AssistantService.create(
        registry={"auto_flip": _AutoFlip},
        lookup=lambda _name: None,
        chooser=_Chooser(),  # type: ignore[arg-type]
        hub=lambda: hub or _Hub(provider),
        guides=write_guides(tmp_path / "guides").root,
    )


def _collection(include_cards: bool = True) -> CollectionContext:
    view = StubView()
    view.note_table[603] = RESILIENT
    return CollectionContext.create(
        lambda fn: fn(view),
        repo=StubRepo(),
        registry={},
        include_cards=include_cards,
        index=CollectionIndex(Tokenizer()),
    )


def _cite_from_tool(marker_line: str):
    """A final turn that cites the first source a tool returned, quoting the line given."""

    def answer(messages) -> ChatTurn:
        tool = next(m for m in messages if m.role == "tool")
        marker = tool.content.split('id="', 1)[1].split('"', 1)[0]
        line = next(ln for ln in tool.content.splitlines() if marker_line in ln)
        return ChatTurn(f"{line} [{marker}]", (), {"in": 300, "out": 30})

    return answer


def _events(service, question, **kwargs):
    return list(service.answer_stream(question, **kwargs))


def _turns(n: int, chars: int = 200) -> tuple[Turn, ...]:
    return tuple(
        Turn(
            f"Question {i} about Auto Flip?",
            "The timer. " * (chars // 11) + "[S1]",
            True,
        )
        for i in range(n)
    )


class TestAConversation:
    """The earlier turns are messages of the agent's chat, within their share of the window."""

    def _first_request(self, tmp_path, history, window=None):
        provider = _Agent(ChatTurn(_GOOD + " [S1]"), window=window)
        _events(
            _service(tmp_path, provider),
            "How do I pause it?",
            history=history,
            previous=history[-1].question,
        )
        return provider

    def test_they_come_between_the_rules_and_the_question_verbatim(self, tmp_path):
        provider = self._first_request(tmp_path, _turns(2))

        [chat] = provider.chats
        roles = [m.role for m in chat["messages"]]
        assert roles == ["system", "user", "assistant", "user", "assistant", "user"]
        assert chat["messages"][1].content == "Question 0 about Auto Flip?"
        assert "[S1]" not in chat["messages"][2].content
        assert chat["tools"]  # tools are offered
        assert len(provider.rewrites) == 1

    def test_on_the_assumed_window_the_oldest_go_and_the_tools_keep_their_room(
        self, tmp_path
    ):
        provider = self._first_request(tmp_path, _turns(8, chars=3000))

        [chat] = provider.chats
        asked = [m.content for m in chat["messages"][1:-1] if m.role == "user"]
        assert asked and asked[-1] == "Question 7 about Auto Flip?"
        assert "Question 0 about Auto Flip?" not in asked
        assert chat["tools"]
        # At least a round of results still fits before the loop stops offering tools.
        size = ContextBudget.tokens("\n".join(m.content for m in chat["messages"]))
        assert size + 1400 <= AgentPolicy().input_tokens

    def test_a_large_window_holds_every_turn(self, tmp_path):
        provider = self._first_request(
            tmp_path, _turns(8, chars=3000), window=ContextWindow(128_000)
        )

        [chat] = provider.chats
        asked = [m.content for m in chat["messages"][1:-1] if m.role == "user"]
        assert len(asked) == 8 and chat["tools"]


class TestAnsweringWithTools:
    def test_tools_run_then_the_answer_streams_and_cites_what_they_read(self, tmp_path):
        provider = _Agent(
            ChatTurn(
                "", (ToolCall.parse("c1", "search_notes", {"query": "resilient"}),)
            ),
            _cite_from_tool('Card "mean2word"'),
        )
        service = _service(tmp_path, provider)

        events = _events(
            service, "How is my word 'resilient' doing?", collection=_collection()
        )

        kinds = [type(e) for e in events]
        assert kinds[0] is Begin and kinds[1] is Step and kinds[-1] is Final
        assert Chunk in kinds
        step = events[1]
        assert str(step.label) == "Searching your notes for resilient…"
        assert step.label.vi == "Đang tìm trong note của bạn: resilient…"
        reply = events[-1].reply
        assert reply.kind is ReplyKind.ANSWER and reply.steps == 1
        [note] = [c for c in reply.citations if c.ref.kind == "note"]
        assert note.ref.path == "603" and "overdue by 2 days" in note.text
        assert reply.usage == {"in": 300, "out": 30}

    def test_the_tools_offered_follow_what_the_learner_lets_it_read(self, tmp_path):
        provider = _Agent(ChatTurn(_GOOD + " [S1]"))
        service = _service(tmp_path, provider)

        _events(service, "How do I pause Auto Flip?", collection=_collection(False))

        assert provider.chats[0]["tools"] == [
            "search_guides",
            "search_code",
            "list_decks",
            "deck_stats",
            "get_templates",
        ]

    def test_without_the_collection_only_guides_and_code_are_offered(self, tmp_path):
        provider = _Agent(ChatTurn(_GOOD + " [S1]"))

        _events(_service(tmp_path, provider), "How do I pause Auto Flip?")

        assert provider.chats[0]["tools"] == ["search_guides", "search_code"]

    def test_text_before_a_tool_is_dropped_from_the_draft(self, tmp_path):
        provider = _Agent(
            ChatTurn(
                "Let me look that up in the guides first.",
                (ToolCall.parse("c1", "search_guides", {"query": "Auto Flip timer"}),),
            ),
            ChatTurn(_GOOD + " [S1]"),
        )

        events = _events(_service(tmp_path, provider), "How do I pause Auto Flip?")

        after = events[[type(e) for e in events].index(Step) + 1 :]
        drafted = "".join(e.text for e in after if isinstance(e, Chunk))
        assert "Let me look" not in drafted and "Ctrl+J" in drafted
        assert events[-1].reply.kind is ReplyKind.ANSWER

    def test_a_deck_source_lets_its_deck_be_browsed(self, tmp_path):
        provider = _Agent(
            ChatTurn(
                "", (ToolCall.parse("c1", "deck_stats", {"deck": "Spanish Verbs"}),)
            ),
            _cite_from_tool("Today:"),
        )

        reply = _events(
            _service(tmp_path, provider),
            "How many cards are due in my Spanish Verbs deck?",
            collection=_collection(),
        )[-1].reply

        assert reply.kind is ReplyKind.ANSWER
        assert "Spanish Verbs" in reply.collection_decks

    def test_a_claim_no_tool_result_supports_is_dropped(self, tmp_path):
        provider = _Agent(
            ChatTurn(
                "", (ToolCall.parse("c1", "search_notes", {"query": "resilient"}),)
            ),
            lambda messages: ChatTurn(
                "Your word resilient is mastered and never comes back again. [S2]"
            ),
        )

        reply = _events(
            _service(tmp_path, provider),
            "How is my word 'resilient' doing?",
            collection=_collection(),
        )[-1].reply

        assert reply.kind is ReplyKind.UNMATCHED


class TestFallingBack:
    def test_a_provider_that_refuses_tools_answers_in_one_call_from_then_on(
        self, tmp_path
    ):
        provider = _Agent(
            ProviderError("tools param requires --jinja flag", status_code=400),
            plain=[_GOOD, " [S1]"],
        )
        service = _service(tmp_path, provider)

        first = _events(service, "How do I pause Auto Flip?")
        provider._plain = [_GOOD, " [S1]"]
        _events(service, "How do I pause Auto Flip's timer?")

        assert first[-1].reply.kind is ReplyKind.ANSWER
        assert len(provider.chats) == 1 and len(provider.streams) == 2

    def test_a_refusal_expires_and_tools_are_tried_again(
        self, tmp_path, monkeypatch, caplog
    ):
        caplog.set_level("INFO", logger="omnia")
        now = [1000.0]
        monkeypatch.setattr(agentic, "monotonic", lambda: now[0])
        provider = _Agent(
            ProviderError("tools param requires --jinja flag", status_code=400),
            ChatTurn(_GOOD + " [S1]"),
            plain=[_GOOD, " [S1]"],
        )
        service = _service(tmp_path, provider)

        _events(service, "How do I pause Auto Flip?")
        now[0] += agentic.AgentTurn.REFUSAL_TTL - 1
        _events(service, "How do I pause Auto Flip's timer?")
        assert len(provider.chats) == 1  # still remembered
        now[0] += 1
        last = _events(service, "How do I pause the Auto Flip timer?")

        assert len(provider.chats) == 2 and last[-1].reply.kind is ReplyKind.ANSWER
        assert "trying tools with omnia-infer again (5 minutes passed" in caplog.text

    def test_a_rebuilt_provider_is_tried_with_tools_at_once(self, tmp_path, caplog):
        caplog.set_level("INFO", logger="omnia")
        refusing = _Agent(
            ProviderError("tools param requires --jinja flag", status_code=400),
            plain=[_GOOD, " [S1]"],
        )
        fixed = _Agent(ChatTurn(_GOOD + " [S1]"))
        hub = _Hub(refusing)
        service = _service(tmp_path, refusing, hub=hub)

        _events(service, "How do I pause Auto Flip?")
        hub.provider = fixed  # the settings changed: the hub built a new provider
        last = _events(service, "How do I pause Auto Flip's timer?")

        assert len(fixed.chats) == 1 and last[-1].reply.kind is ReplyKind.ANSWER
        assert "again (its settings changed" in caplog.text

    def test_a_server_error_answers_in_one_call_without_being_remembered(
        self, tmp_path
    ):
        provider = _Agent(
            ProviderError("HTTP 500", status_code=500),
            ChatTurn(_GOOD + " [S1]"),
            plain=[_GOOD, " [S1]"],
        )
        service = _service(tmp_path, provider)

        _events(service, "How do I pause Auto Flip?")
        _events(service, "How do I pause Auto Flip's timer?")

        assert len(provider.chats) == 2 and len(provider.streams) == 1

    def test_a_failure_after_a_tool_ran_is_offline(self, tmp_path):
        provider = _Agent(
            ChatTurn("", (ToolCall.parse("c1", "search_guides", {"query": "x"}),)),
            ProviderError("HTTP 503", status_code=503),
        )

        reply = _events(_service(tmp_path, provider), "How do I pause Auto Flip?")[
            -1
        ].reply

        assert reply.kind is ReplyKind.OFFLINE and "503" in reply.detail
        assert provider.streams == []


class TestAModelThatWritesNoAnswer:
    """ADR-081: an empty reply is the model failing, never "the guides don't say"."""

    @pytest.mark.parametrize(
        "written",
        ["", "<think>The timer… the guides say", "<think>planned it all</think>\n\n"],
    )
    def test_it_is_a_model_failure_said_so(self, tmp_path, written):
        provider = _Agent(
            ChatTurn("", (ToolCall.parse("c1", "search_guides", {"query": "x"}),)),
            ChatTurn(written),
        )

        reply = _events(_service(tmp_path, provider), "How do I pause Auto Flip?")[
            -1
        ].reply

        assert reply.kind is ReplyKind.OFFLINE
        assert str(reply.detail).startswith("The model wrote no answer")
        assert reply.suggestions  # sections to read instead

    def test_no_answer_said_is_still_unknown(self, tmp_path):
        provider = _Agent(ChatTurn("NO_ANSWER"))

        reply = _events(_service(tmp_path, provider), "How do I pause Auto Flip?")[
            -1
        ].reply

        assert reply.kind is ReplyKind.UNKNOWN


class TestStopping:
    def test_stop_ends_the_agent_and_closes_its_stream(self, tmp_path):
        provider = _Agent(ChatTurn(_GOOD + " [S1]"))
        asked = []

        def stop() -> bool:
            asked.append(1)
            return len(asked) > 2

        reply = _events(
            _service(tmp_path, provider), "How do I pause Auto Flip?", stop=stop
        )[-1].reply

        assert reply.kind is ReplyKind.CANCELLED and provider.closed == 1


class TestTheAnswersLanguage:
    @pytest.mark.parametrize(
        "question,asked",
        [
            ("Auto Flip tạm dừng thế nào?", "Answer in Vietnamese."),
            ("How do I pause Auto Flip?", "Answer in English."),
        ],
    )
    def test_the_answer_is_asked_in_the_question_s_language(
        self, tmp_path, question, asked
    ):
        provider = _Agent(ChatTurn(_GOOD + " [S1]"))

        _events(
            _service(tmp_path, provider),
            question,
            language="en" if "tạm" in question else "vi",
        )

        assert provider.chats[0]["messages"][-1].content.endswith(asked)


class TestSmallTalk:
    @pytest.mark.parametrize(
        "said,language,starts",
        [
            ("hi", "vi", "Hi! I'm the Omnia Assistant."),
            ("cảm ơn", "en", "Không có chi!"),
            ("ok", "en", "Got it."),
        ],
    )
    def test_a_friendly_reply_in_its_own_language_and_no_model(
        self, tmp_path, said, language, starts
    ):
        provider = _Agent()

        [final] = _events(_service(tmp_path, provider), said, language=language)

        assert final.reply.kind is ReplyKind.SMALL_TALK
        assert final.reply.markdown.startswith(starts)
        assert provider.chats == [] and provider.streams == []


class TestAnAnswerWithNoMarker:
    def test_it_is_asked_once_more_with_its_sources_markers(self, tmp_path):
        provider = _Agent(
            ChatTurn(
                "", (ToolCall.parse("c1", "search_guides", {"query": "Auto Flip"}),)
            ),
            ChatTurn(_GOOD),
            ChatTurn(_GOOD + " [S1]"),
        )

        events = _events(_service(tmp_path, provider), "How do I pause Auto Flip?")

        steps = [str(e.label) for e in events if isinstance(e, Step)]
        assert steps[-1] == "Matching the answer to its sources…"
        assert provider.chats[-1]["tools"] == []
        assert "cites no source" in provider.chats[-1]["messages"][-1].content
        assert events[-1].reply.kind is ReplyKind.ANSWER

    def test_a_paragraph_marked_as_the_models_own_is_not_asked_again(self, tmp_path):
        provider = _Agent(ChatTurn("[OWN] “Flip” is a verb."))

        reply = _events(
            _service(tmp_path, provider), "Is the word Auto Flip a verb or a noun?"
        )[-1].reply

        assert len(provider.chats) == 1
        assert reply.own_knowledge and reply.markdown == "“Flip” is a verb."

    def test_a_cited_answer_is_not_asked_again(self, tmp_path):
        provider = _Agent(ChatTurn(_GOOD + " [S1]"))

        _events(_service(tmp_path, provider), "How do I pause Auto Flip?")

        assert len(provider.chats) == 1


class TestTheModelsWindow:
    """The answer's budget follows the model's real window (8,192 assumed when unknown)."""

    def test_a_16k_window_lets_the_answer_write_more_than_3000_tokens(self, tmp_path):
        provider = _Agent(
            ChatTurn(
                "", (ToolCall.parse("c1", "search_guides", {"query": "Auto Flip"}),)
            ),
            ChatTurn(_GOOD + " [S1]"),
            window=ContextWindow(16384),
        )

        events = _events(_service(tmp_path, provider), "How do I pause Auto Flip?")

        assert events[-1].reply.kind is ReplyKind.ANSWER
        assert [chat["max_tokens"] > 3000 for chat in provider.chats] == [True, True]

    def test_the_log_names_the_window_in_plain_words(self, tmp_path, caplog):
        caplog.set_level("INFO", logger="omnia")

        _events(_service(tmp_path, _Agent(ChatTurn(_GOOD + " [S1]"))), "Auto Flip?")
        _events(
            _service(
                tmp_path, _Agent(ChatTurn(_GOOD + " [S1]"), window=ContextWindow(16384))
            ),
            "Auto Flip?",
        )

        assert "tokens of a window of unknown size" in caplog.text
        assert "tokens of a window of 16384 tokens" in caplog.text
        assert "a an" not in caplog.text

    def test_an_unknown_window_keeps_the_assumed_8192(self, tmp_path):
        provider = _Agent(ChatTurn(_GOOD + " [S1]"))

        _events(_service(tmp_path, provider), "How do I pause Auto Flip?")

        assert provider.chats[0]["max_tokens"] == 3000

    def test_the_rewrite_with_markers_is_budgeted_from_the_window_too(self, tmp_path):
        provider = _Agent(
            ChatTurn(_GOOD), ChatTurn(_GOOD + " [S1]"), window=ContextWindow(16384)
        )

        _events(_service(tmp_path, provider), "How do I pause Auto Flip?")

        assert len(provider.chats) == 2 and provider.chats[-1]["max_tokens"] > 3000
