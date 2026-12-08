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
"""

from __future__ import annotations

import re
from collections.abc import Iterator, Mapping, Sequence
from functools import lru_cache
from typing import Any, Optional

from omnia.core.intelligence.assistant import READY, Final, ModelPick, ReplyKind
from omnia.core.intelligence.providers.llm.base import StreamChunk
from omnia.core.intelligence.providers.llm.chat import (
    ChatMessage,
    ChatTurn,
    ToolCall,
    ToolSpec,
)
from scripts.evaluation.harness import AssistantHarness, ProviderHub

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
        "Mỗi cụm từ khóa (key phrase) được tính là đã nói khi ít nhất một tỷ lệ threshold "
        "các từ nội dung (content words) của nó xuất hiện trong transcript, theo bất kỳ thứ "
        "tự nào.",
    ),
    (
        "stopwords are dropped",
        "Trước khi so sánh, cả hai văn bản được chuẩn hóa (normalised): case-folded, bỏ "
        "punctuation; với tiếng Anh, stopwords bị bỏ và mỗi từ được rút về stem, nên "
        "invested khớp với investing.",
    ),
    (
        "score >= ``good_from``",
        "Chỉ khi bật grade speaking cards from coverage, tỷ lệ key phrases đã nói mới thành "
        "điểm qua ease pipeline: từ easy_from (0.95) là Easy, từ good_from (0.8) là Good, từ "
        "hard_from (0.5) là Hard, dưới đó là Again.",
    ),
    (
        "a note without key phrases is never",
        "Một note không có key phrases thì không bao giờ được chấm (never graded).",
    ),
)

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
    """

    supports_tools = True
    #: What it thinks before it writes (gemma-4-26b thought about 1,050 tokens for this one).
    THINKING = 1100

    def __init__(
        self,
        plan: Sequence[Sequence[tuple[str, Mapping[str, Any]]]],
        claims: Sequence[tuple[str, str]],
    ) -> None:
        self._plan = [list(calls) for calls in plan]
        self._claims = claims
        self.asked: list[list[ChatMessage]] = []
        self.budgets: list[Optional[int]] = []

    def stream_chat_with_tools(
        self,
        messages: Sequence[ChatMessage],
        tools: Sequence[ToolSpec],
        *,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> Iterator[Any]:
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


def _ask(question: str, model: _ReasoningAgent):
    service, hub = _service()
    hub.provider = model
    [final] = [
        event
        for event in service.answer_stream(question, language="vi")
        if isinstance(event, Final)
    ]
    return final.reply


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
        assert (
            "SOURCES above" in guides
        )  # the prompt's own sections are named, not resent
        assert len(_CODE_SOURCE.findall(code)) == 3


class TestWhatNeitherTheGuidesNorTheCodeHold:
    def test_it_is_still_unknown(self):
        model = _ReasoningAgent(_ABSENT_PLAN, _ABSENT_CLAIMS)

        reply = _ask(_ABSENT, model)

        assert reply.kind is ReplyKind.UNKNOWN
        assert not reply.markdown and not reply.citations
