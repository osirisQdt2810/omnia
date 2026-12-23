"""The answer eval asks a follow-up directive after its conversation
(``scripts/evaluation/answer_eval.py``, ADR-137), with no live model."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

from omnia.core.intelligence.assistant import READY, ModelPick, ReplyKind
from omnia.core.intelligence.assistant.guard import SupportCheck
from omnia.core.intelligence.providers.llm.provider import StreamChunk
from scripts.evaluation.answer_eval import AnswerEval
from scripts.evaluation.eval_set import EvalItem
from scripts.evaluation.harness import AssistantHarness, ProviderHub, RecordingProvider


class _Model:
    """A model that writes NO_ANSWER, keeping the question each answer was asked."""

    def __init__(self) -> None:
        self.asked: list[str] = []

    def stream_text(self, parts: Any, **kwargs: Any) -> Iterator[StreamChunk]:
        if not str(kwargs.get("system", "")).startswith("You rewrite"):
            suffix = parts.suffix
            self.asked.append(suffix.split("<question>\n")[1].split("\n</question>")[0])
        yield StreamChunk(text="NO_ANSWER")


def test_the_follow_up_items_are_asked_in_their_conversation():
    items = [item for item in EvalItem.load_all() if item.group == "followup"]
    model = _Model()
    recorder = RecordingProvider(model)
    service = AssistantHarness.service(
        ProviderHub(recorder), ModelPick("", False, READY, "fake", "fake")
    )

    rows = AnswerEval.run(
        service, recorder, items, SupportCheck(service.knowledge.tokenizer)
    )

    assert len(items) == 4 and all(item.question for item in items)
    assert {row.item.final for row in rows} == {"redo", "nothing_to_redo"}
    # Every redo re-asks the conversation's first question; nothing else is ever asked.
    assert set(model.asked) == {"What does Audio Speed do?"}
    [alone] = [row for row in rows if not row.item.history]
    assert alone.kind is ReplyKind.SMALL_TALK
    assert "follow-up directive" in AnswerEval.table(rows, "fake")
