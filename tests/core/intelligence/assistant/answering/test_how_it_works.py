"""A "how does it work" question, answered from what Omnia's code shows (ADR-069, ADR-070).

A learner asked, in Vietnamese, how Voice Answer works, which model does what, why it grades
and how key phrases are compared, and was told "Omnia's guides don't say". The configured model
(gemma-4-26b on vLLM, a reasoning model) had searched the guides and the code, then spent all
500 tokens of its answer budget thinking, and wrote nothing: an empty reply reads as "unknown".

Here a scripted reasoning model does the same over the shipped guides and Omnia's own code: it
makes the live model's searches, then needs :attr:`_ReasoningAgent.THINKING` tokens before it
writes, and writes, in Vietnamese, what the code it read shows, each claim cited to the piece of
code that states it (a claim whose evidence it was not shown is left out). So these tests hold
that the answer budget leaves room to think and answer, that the code search is not crowded out
by guide sections the prompt already carries, and that a Vietnamese explanation of English code
survives the audit; and that a question neither the guides nor the code answer is still unknown.

**A follow-up.** The learner then asked about one step of that answer ("the step 'So sánh toàn
bộ: …' — what is it for, is it shown, is its output in [0,1]?") without naming Voice Answer.
Read alone, its words found Memory Stages' templates and the AI settings; the answer cited them
and the audit dropped most of it. Here the same conversation is replayed the way chat systems
carry one: the scripted model is sent the first turn as messages, rewrites the follow-up as a
standalone search query that names Voice Answer, and retrieval searches for that — the pack is
Voice Answer's, carries the code the last answer cited, and the answer cites ``semantic.py``. A
new topic after it, rewritten as itself, is not pulled back to Voice Answer.
"""

from __future__ import annotations

import re
from collections.abc import Iterator, Mapping, Sequence
from functools import lru_cache
from typing import Any, Optional

import pytest

from omnia.core.intelligence.assistant import (
    READY,
    Final,
    Grounded,
    ModelPick,
    ReplyKind,
)
from omnia.core.intelligence.assistant.answering.prompting import ContextBudget, Turn
from omnia.core.intelligence.assistant.conversation_record import ConversationRecord
from omnia.core.intelligence.providers.llm.chat import (
    ChatMessage,
    ChatTurn,
    ToolCall,
    ToolSpec,
)
from omnia.core.intelligence.providers.llm.provider import StreamChunk
from scripts.evaluation.harness import AssistantHarness, ProviderHub

#: A guide source block, as the tools write it: its marker and its body.
_GUIDE_SOURCE = re.compile(
    r'<source id="(S\d+)" kind="guide"[^>]*>\n(.*?)\n</source>', re.S
)
#: A code source block, as the tools write it.
_CODE_SOURCE = re.compile(
    r'<source id="(S\d+)" kind="code"[^>]*>\n(.*?)\n</source>', re.S
)

_FLOW = (
    "Voice Answer hoạt động như thế nào (flow của nó)? Có nhiều bước và nhiều model, mình "
    "không hiểu mỗi cái làm gì. Và tại sao hiện tại nó lại chấm điểm? Phương pháp chấm điểm "
    "là gì, các key phrase được so sánh như thế nào?"
)
#: The live model's searches for it, then one more for how the words are compared.
_FLOW_PLAN = (
    (
        ("search_guides", {"query": "Voice Answer"}),
        (
            "search_code",
            {"query": "Voice Answer grading logic key phrases comparison"},
        ),
    ),
    (
        (
            "search_code",
            {"query": "Voice Answer key phrase coverage normalised words stopwords"},
        ),
    ),
)
#: What the answer explains: the words a code source must hold, and the claim made from them.
_FLOW_CLAIMS = (
    (
        "each key phrase is covered when at least",
        "Mỗi cụm từ khóa (key phrase) được xếp thẳng hàng với transcript theo thứ tự, và "
        "được tính là đã nói khi ít nhất một tỷ lệ threshold của nó khớp.",
    ),
    (
        "stopwords are dropped",
        "Trước khi so sánh, cả hai văn bản được chuẩn hóa (normalised): case-folded, bỏ "
        "punctuation; với tiếng Anh, stopwords bị bỏ và mỗi từ được rút về stem, nên "
        "invested khớp với investing.",
    ),
    (
        "score >= ``good_from``",
        "Chỉ khi bật Grade spoken answers, tỷ lệ key phrases đã nói mới thành "
        "điểm qua ease pipeline: từ easy_from (0.95) là Easy, từ good_from (0.8) là Good, từ "
        "hard_from (0.5) là Hard, dưới đó là Again.",
    ),
    (
        "only a language the check cannot split into words",
        "Chỉ ngôn ngữ mà phần kiểm tra không tách được thành từ thì không bao giờ được chấm.",
    ),
)

#: The first question again, its searches reaching the meaning check's code too.
_FLOW_SEMANTIC_PLAN = (
    *_FLOW_PLAN,
    (
        (
            "search_code",
            {"query": "Voice Answer semantic similarity meaning embeddings"},
        ),
    ),
)
_FLOW_SEMANTIC_CLAIMS = (
    *_FLOW_CLAIMS,
    (
        "similarity of MEANING, from sentence embeddings",
        "So sánh toàn bộ: cả câu nói (transcript) được so với đáp án mẫu theo nghĩa "
        "(similarity of meaning), bằng sentence embeddings.",
    ),
)
#: The follow-up: it quotes a step of the last answer and names no feature.
_STEP = (
    "Bước 'So sánh toàn bộ: …' dùng để làm gì? Có hiển thị gì trên UI không? Output của "
    "nó là một số trong khoảng [0,1] phải không?"
)
#: The standalone search query a model shown the conversation rewrites it as.
_STEP_QUERY = (
    "Voice Answer 'So sánh toàn bộ' whole-answer meaning similarity step: shown?"
)
#: Its searches: the model reads the conversation, so it names the feature.
_STEP_PLAN = (
    (("search_guides", {"query": "Voice Answer whole answer comparison"}),),
    (("search_code", {"query": "Voice Answer whole spoken answer similarity shown"}),),
)
_STEP_CLAIMS = (
    (
        "the similarity of the whole spoken answer to the model answer (shown, never graded)",
        "Bước này tính similarity của toàn bộ câu nói (whole spoken answer) với model "
        "answer; nó chỉ được hiển thị (shown), không bao giờ dùng để chấm điểm (never "
        "graded).",
    ),
)
#: What the follow-up's words alone found (other features' guides, never Voice Answer's).
_ELSEWHERE = ("memory-stages", "ai-settings", "answer-grading", "assistant")

_ABSENT = "Omnia xuất thẻ sang Quizlet như thế nào, và nó đồng bộ ra sao?"
_ABSENT_PLAN = (
    (
        ("search_guides", {"query": "Quizlet export"}),
        ("search_code", {"query": "Quizlet export sync"}),
    ),
)
_ABSENT_CLAIMS = (("quizlet", "Omnia xuất thẻ sang Quizlet."),)


class _ReasoningAgent:
    """A reasoning model with tools (see the module docstring).

    Args:
        plan: Per round, the calls to make: ``(tool name, arguments)``.
        claims: ``(evidence, claim)``: the claim is made, citing the first code source whose
            text holds the evidence, only when one does; none made is ``NO_ANSWER``.
        query: What it rewrites a follow-up as, when asked to (``""``: it is never asked).
    """

    supports_tools = True
    #: What it thinks before it writes (gemma-4-26b thought about 1,050 tokens for this one).
    THINKING = 1100

    def __init__(
        self,
        plan: Sequence[Sequence[tuple[str, Mapping[str, Any]]]],
        claims: Sequence[tuple[str, str]],
        query: str = "",
    ) -> None:
        self._plan = [list(calls) for calls in plan]
        self._claims = claims
        self._query = query
        self.asked: list[list[ChatMessage]] = []
        self.budgets: list[Optional[int]] = []
        self.rewrites: list[list[ChatMessage]] = []

    def stream_chat_with_tools(
        self,
        messages: Sequence[ChatMessage],
        tools: Sequence[ToolSpec],
        *,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> Iterator[Any]:
        if messages[0].content.startswith("You rewrite"):
            self.rewrites.append(list(messages))
            yield StreamChunk(text=self._query)
            yield ChatTurn(self._query, (), {"in": 0, "out": 0})
            return
        self.asked.append(list(messages))
        self.budgets.append(max_tokens)
        offered = {spec.name for spec in tools}
        if self._plan and offered:
            calls = tuple(
                ToolCall.parse(f"call_{len(self.asked)}_{i}", name, dict(arguments))
                for i, (name, arguments) in enumerate(self._plan.pop(0))
                if name in offered
            )
            yield ChatTurn("", calls, {"in": 0, "out": 0})
            return
        text = self._answer(messages)
        if max_tokens is not None and max_tokens < self.THINKING + len(text) // 3:
            # The budget went on thinking: the server sent no text (finish_reason "length").
            text = ""
        if text:
            yield StreamChunk(text=text)
        yield ChatTurn(text, (), {"in": 0, "out": 0})

    def _answer(self, messages: Sequence[ChatMessage]) -> str:
        shown = "\n".join(message.content for message in messages)
        blocks = _CODE_SOURCE.findall(shown)
        paragraphs = []
        for evidence, claim in self._claims:
            marker = next(
                (m for m, body in blocks if evidence.casefold() in body.casefold()),
                None,
            )
            if marker:
                paragraphs.append(f"{claim} [{marker}]")
        return "\n\n".join(paragraphs) or "NO_ANSWER"


@lru_cache(maxsize=1)
def _service() -> tuple[Any, ProviderHub]:
    """The Assistant over the shipped guides and Omnia's code (built once), and its hub."""
    hub = ProviderHub(None)
    pick = ModelPick("", False, READY, "reasoning", "reasoning")
    return AssistantHarness.service(hub, pick, code=True), hub


def _ask(question: str, model: _ReasoningAgent, history: Sequence[Turn] = ()):
    service, hub = _service()
    hub.provider = model
    [final] = [
        event
        for event in service.answer_stream(question, language="vi", history=history)
        if isinstance(event, Final)
    ]
    return final.reply


@lru_cache(maxsize=1)
def _after_flow() -> tuple[Turn, ...]:
    """The conversation once the first question is answered, kept as the pane keeps it."""
    reply = _ask(_FLOW, _ReasoningAgent(_FLOW_SEMANTIC_PLAN, _FLOW_SEMANTIC_CLAIMS))
    assert reply.kind is ReplyKind.ANSWER, reply
    record = ConversationRecord.new(0.0)
    record.add(_FLOW, reply, 1.0)
    return record.history()


#: A source block's id, kind and title, as the model reads it.
_SOURCE = re.compile(r'<source id="(S\d+)" kind="(\w+)" title="([^"]*)"')


def _pack(model: _ReasoningAgent) -> list[tuple[str, str, str]]:
    """The sources the first request carried (the pack, the last message)."""
    return _SOURCE.findall(model.asked[0][-1].content)


def _grounded(question: str, history: Sequence[Turn], query: str = "") -> Grounded:
    """What the agent's pack for ``question`` is grounded in, after ``history``, searched
    with ``query`` (the question itself by default)."""
    service, _hub = _service()
    return service.grounding.ground(
        question,
        query=query,
        verdict=service.guard.check(question),
        history=history,
        setup=None,
        live_facts=None,
        collection=None,
        language="vi",
        canary="test",
        budget=ContextBudget.agent(),
        tools="guides",
    )


def _owners(grounded: Grounded) -> list[str]:
    """Whose each source of the pack is: a guide's key, a code folder."""
    return [slot.passage.ref.key for slot in grounded.prompt.sources]


class TestHowVoiceAnswerWorks:
    def test_it_is_answered_from_the_code_with_every_claim_cited(self):
        reply = _ask(_FLOW, _ReasoningAgent(_FLOW_PLAN, _FLOW_CLAIMS))

        assert reply.kind is ReplyKind.ANSWER, reply
        assert not reply.trimmed, reply.markdown
        for _evidence, claim in _FLOW_CLAIMS:
            assert claim in reply.markdown
        cited = {c.ref.path for c in reply.citations if c.ref.kind == "code"}
        assert cited == {
            "plugins/reviewing/voice_answer/matching/coverage.py",
            "plugins/reviewing/voice_answer/matching/grading.py",
        }

    def test_the_answer_has_room_to_think_first(self):
        model = _ReasoningAgent(_FLOW_PLAN, _FLOW_CLAIMS)

        _ask(_FLOW, model)

        assert model.budgets[-1] is not None
        assert model.budgets[-1] >= _ReasoningAgent.THINKING + 500

    def test_the_code_search_beside_a_guide_search_reads_every_piece(self):
        model = _ReasoningAgent(_FLOW_PLAN, _FLOW_CLAIMS)

        _ask(_FLOW, model)

        first_round = [m for m in model.asked[1] if m.role == "tool"]
        guides, code = (m.content for m in first_round)
        carried = {
            marker
            for m in model.asked[0]
            for marker, *_ in _SOURCE.findall(m.content or "")
        }
        # A guide section the prompt already carries is named, not sent again (which ones the
        # prompt carries follows the shipped guides; the ledger's own tests pin the naming).
        for marker, body in _GUIDE_SOURCE.findall(guides):
            if marker in carried:
                assert body == "(in the SOURCES above)"
        assert len(_CODE_SOURCE.findall(code)) == 3


class TestWhatNeitherTheGuidesNorTheCodeHold:
    def test_it_is_still_unknown(self):
        model = _ReasoningAgent(_ABSENT_PLAN, _ABSENT_CLAIMS)

        reply = _ask(_ABSENT, model)

        assert reply.kind is ReplyKind.UNKNOWN
        assert not reply.markdown and not reply.citations


class TestAFollowUpThatNamesNoFeature:
    def test_read_alone_its_words_find_other_features(self):
        owners = _owners(_grounded(_STEP, ()))

        # The feature the conversation is about comes last, when its words find it at all.
        assert owners[0] in _ELSEWHERE
        assert "voice-answer" not in owners[:-1]

    def test_the_model_reads_the_first_turn_as_messages_verbatim(self):
        model = _ReasoningAgent(_STEP_PLAN, _STEP_CLAIMS, _STEP_QUERY)
        history = _after_flow()

        _ask(_STEP, model, history)

        system, question, answer, *rest = model.asked[0]
        assert (system.role, question.role, answer.role) == (
            "system",
            "user",
            "assistant",
        )
        assert question.content == _FLOW
        assert "So sánh toàn bộ" in answer.content
        assert not re.search(
            r"\[S\d+\]", answer.content
        )  # its markers named its sources
        assert [m.role for m in rest] == ["user"] and "<question>" in rest[0].content

    def test_it_is_rewritten_with_the_conversation_and_the_rewrite_is_searched(self):
        model = _ReasoningAgent(_STEP_PLAN, _STEP_CLAIMS, _STEP_QUERY)

        _ask(_STEP, model, _after_flow())

        [rewrite] = model.rewrites
        assert _FLOW in rewrite[-1].content and _STEP in rewrite[-1].content
        titles = [title for _i, _kind, title in _pack(model)]
        assert titles and all(
            title.startswith("Voice Answer") or "voice_answer" in title
            for title in titles
        ), titles

    def test_with_its_rewrite_its_pack_is_voice_answer_s(self):
        grounded = _grounded(_STEP, _after_flow(), _STEP_QUERY)

        owners = _owners(grounded)
        assert "voice-answer" in owners
        assert not any(key in _ELSEWHERE for key in owners), owners
        assert all(
            key == "voice-answer" or key.startswith("plugins/reviewing/voice_answer")
            for key in owners
        ), owners

    def test_its_pack_carries_the_code_the_last_answer_cited(self):
        grounded = _grounded(_STEP, _after_flow(), _STEP_QUERY)

        paths = [slot.passage.ref.path for slot in grounded.prompt.sources]
        assert "plugins/reviewing/voice_answer/matching/semantic.py" in paths
        assert any("So sánh toàn bộ" in m.content for m in grounded.prompt.history)

    def test_its_searches_name_what_the_pack_holds(self):
        model = _ReasoningAgent(_STEP_PLAN, _STEP_CLAIMS, _STEP_QUERY)

        _ask(_STEP, model, _after_flow())

        code = [m.content for m in model.asked[-1] if m.role == "tool"][-1]
        assert "(in the SOURCES above)" in code  # semantic.py, carried, is not resent

    def test_it_is_answered_from_semantic_py(self):
        model = _ReasoningAgent(_STEP_PLAN, _STEP_CLAIMS, _STEP_QUERY)

        reply = _ask(_STEP, model, _after_flow())

        assert reply.kind is ReplyKind.ANSWER, reply
        assert not reply.trimmed, reply.markdown
        cited = {c.ref.path for c in reply.citations}
        assert "plugins/reviewing/voice_answer/matching/semantic.py" in cited
        assert not any(path.startswith(_ELSEWHERE) for path in cited), cited

    def test_a_first_question_is_not_rewritten(self):
        model = _ReasoningAgent(_FLOW_PLAN, _FLOW_CLAIMS, "never asked")

        _ask(_FLOW, model)

        assert model.rewrites == []


class TestANewTopicAfterIt:
    @pytest.mark.parametrize(
        ("question", "query", "owner"),
        [
            (
                "Overdue Guard xử lý thẻ quá hạn như thế nào?",
                "How Overdue Guard handles overdue cards",
                "overdue-guard",
            ),
            (
                "Làm sao để đồng bộ Omnia giữa hai máy tính?",
                "Sync Omnia settings between two computers",
                "sync",
            ),
        ],
    )
    def test_it_is_not_pulled_back_to_voice_answer(self, question, query, owner):
        grounded = _grounded(question, _after_flow(), query)

        owners = _owners(grounded)
        assert owners and owners[0] == owner, owners
        assert not any("voice" in key for key in owners), owners
