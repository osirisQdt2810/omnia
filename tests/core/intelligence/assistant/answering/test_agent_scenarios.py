"""The learner's questions, answered by the agent with a scripted model (ADR-070).

The eval set's agent items (``plan`` and ``truths``: Memory Stages with Auto Flip, a mean2word
card under Answer Grading and Overdue Guard, what Memory Stages does, the grading order, how
the word *resilient* is doing — each in English and Vietnamese) go through the whole Assistant
as the add-on wires it, over the shipped guides, Omnia's code and a synthetic collection. The
scripted model calls the planned tools, then answers with the source lines that state each truth:
so these tests hold that the TOOLS bring back what the answer needs, that the answer is cited
and survives the audit, and that it is written in the question's language.

Reference truths (from the guides): Memory Stages changes the question's format by recall
(choice under 75%, a hint to 90%, typing from 90%); with Auto Flip a choice or typing box holds
the question and a hint does not wait; Answer Grading grades under 0.70 Hard; the graders act
Answer Grading → Voice Answer → Overdue Guard, and Memory Stages grades nothing (ADR-094).
"""

from __future__ import annotations

from functools import lru_cache

import pytest

from scripts.evaluation.agent import AgentEval, AgentRow
from scripts.evaluation.eval_set import EvalItem

_ITEMS = AgentEval.items()


@lru_cache(maxsize=1)
def _rows() -> dict[str, AgentRow]:
    rows = AgentEval.run(_ITEMS, AgentEval.scripted)
    return {row.item.id: row for row in rows}


def _ids(items: list[EvalItem]) -> list[str]:
    return [item.id for item in items]


class TestTheScenarios:
    def test_every_asked_question_is_in_the_set_in_both_languages(self):
        assert len(_ITEMS) == 10
        assert {item.lang for item in _ITEMS} == {"en", "vi"}

    @pytest.mark.parametrize("item", _ITEMS, ids=_ids(_ITEMS))
    def test_it_is_answered_with_every_truth_cited(self, item):
        row = _rows()[item.id]

        assert row.kind == "answer", row.answer
        assert row.stated_all, row.answer
        assert row.citations

    @pytest.mark.parametrize("item", _ITEMS, ids=_ids(_ITEMS))
    def test_the_planned_tools_ran(self, item):
        planned = [name for calls in item.plan for name, _args in calls]

        assert _rows()[item.id].tools == planned


class TestWhatEachAnswerStandsOn:
    def test_the_word_s_progress_comes_from_its_note(self):
        for item_id in ("collection-en-13", "collection-vi-09"):
            row = _rows()[item_id]
            assert "note" in row.citations
            assert "overdue by 2 days" in row.answer

    def test_the_mean2word_answer_reads_its_template(self):
        row = _rows()["omnia-en-33"]

        assert "template" in row.citations and "{{type:Word}}" in row.answer

    def test_the_grading_order_comes_in_order(self):
        for item_id in ("omnia-en-35", "omnia-vi-25"):
            answer = _rows()[item_id].answer
            positions = [
                answer.index(name) for name in ("| 1 | **Answer", "| 3 | **Overdue")
            ]
            assert positions == sorted(positions)
            assert "Memory Stages" in answer  # it grades nothing (ADR-094)

    def test_a_vietnamese_question_is_answered_from_the_vietnamese_pages(self):
        answer = _rows()["omnia-vi-03"].answer

        assert "giữ câu hỏi lại" in answer
