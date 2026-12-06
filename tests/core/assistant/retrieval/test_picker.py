"""The passages one answer is shown: each named topic first, its links next, then the rest."""

from __future__ import annotations

import pytest

from omnia.core.assistant.knowledge import GuideSource
from omnia.core.assistant.retrieval import (
    LexicalRetriever,
    PassagePicker,
    Pool,
    Tokenizer,
)
from omnia.core.guides import GuideCatalog
from tests.core.assistant.corpus import shipped_service, write_guides

#: A long page that mentions every grader, and outranks the guides that explain them.
_SAMPLE = """# Speaking study guide

## How to use

Typing Accuracy, Overdue Guard and Memory Stages all grade speaking cards here. Typing Accuracy
Overdue Guard Memory Stages speaking cards grade.

| Step | Who |
|---|---|
| 1 | Typing Accuracy does nothing here: no card has a typing box. |
"""
_TYPING = """# Typing Accuracy

## Watch out

Typing Accuracy grades a card with Anki's typing box. Grading order: see
[Grading Status](../grading-status/README.md).
"""
_GRADING = """# Grading Status

## Watch out

The graders act in this order, a later one wins: Typing Accuracy, Memory Stages, Overdue Guard.
"""


def _retriever(tmp_path, pages: dict[str, str]) -> LexicalRetriever:
    for path, text in pages.items():
        (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / path).write_text(text, encoding="utf-8")
    return LexicalRetriever(GuideSource(GuideCatalog(tmp_path)).passages(), Tokenizer())


class TestNamedTopics:
    def test_a_named_guide_gets_its_best_piece_whatever_it_scores(self, tmp_path):
        retriever = _retriever(
            tmp_path,
            {"speaking/README.md": _SAMPLE, "typed-accuracy/README.md": _TYPING},
        )
        query = "Typing Accuracy Overdue Guard Memory Stages speaking"

        unnamed = PassagePicker().pick(query, [Pool(retriever, 1)], language="en")
        named = PassagePicker().pick(
            query, [Pool(retriever, 2, ("speaking", "typed-accuracy"))], language="en"
        )

        assert [h.passage.ref.key for h in unnamed] == ["speaking"]
        assert [h.passage.ref.key for h in named] == ["speaking", "typed-accuracy"]

    def test_a_named_guide_s_links_are_followed_when_the_pool_links(self, tmp_path):
        retriever = _retriever(
            tmp_path,
            {
                "speaking/README.md": _SAMPLE,
                "typed-accuracy/README.md": _TYPING,
                "grading-status/README.md": _GRADING,
            },
        )
        query = "Typing Accuracy speaking"

        linked = PassagePicker().pick(
            query, [Pool(retriever, 2, ("typed-accuracy",), links=True)], language="en"
        )
        plain = PassagePicker().pick(
            query, [Pool(retriever, 2, ("typed-accuracy",))], language="en"
        )

        assert [h.passage.ref.key for h in linked] == [
            "typed-accuracy",
            "grading-status",
        ]
        assert "grading-status" not in [h.passage.ref.key for h in plain]

    def test_the_quota_bounds_the_reserved_too(self, tmp_path):
        retriever = _retriever(
            tmp_path,
            {"speaking/README.md": _SAMPLE, "typed-accuracy/README.md": _TYPING},
        )

        hits = PassagePicker().pick(
            "Typing Accuracy",
            [Pool(retriever, 1, ("typed-accuracy", "speaking"))],
            language="en",
        )

        assert [h.passage.ref.key for h in hits] == ["typed-accuracy"]

    def test_a_code_folder_covers_what_is_under_it(self, tmp_path):
        retriever = _retriever(tmp_path, {"plugins/ta/README.md": _TYPING})
        hit = retriever.scored("Typing Accuracy")[0]

        assert hit.passage.ref.key == "plugins"
        assert PassagePicker().pick(
            "Typing Accuracy", [Pool(retriever, 1, ("plugins",))], language="en"
        )


class TestPieces:
    def test_two_pieces_of_one_section_may_both_be_picked(self, tmp_path):
        long = "# Long\n\n## How to use\n\n" + "\n\n".join(
            f"Paragraph {i} about the reviewer and its grading table."
            for i in range(60)
        )
        retriever = _retriever(tmp_path, {"long/README.md": long})

        hits = PassagePicker().pick(
            "reviewer grading table", [Pool(retriever, 3)], language="en"
        )

        assert len({h.passage.ref.section for h in hits}) == 1
        assert len({h.passage.part for h in hits}) == 3

    def test_a_piece_and_its_translation_are_never_both_picked(self, tmp_path):
        retriever = LexicalRetriever(
            GuideSource(write_guides(tmp_path)).passages(), Tokenizer()
        )

        hits = PassagePicker().pick(
            "Auto Flip Ctrl+J", [Pool(retriever, 10)], language="en"
        )
        chunks = [h.passage.chunk for h in hits]

        assert len(chunks) == len(set(chunks))

    @pytest.mark.parametrize("language", ["en", "vi"])
    def test_a_piece_is_shown_in_the_answer_s_language(self, tmp_path, language):
        retriever = LexicalRetriever(
            GuideSource(write_guides(tmp_path)).passages(), Tokenizer()
        )

        hits = PassagePicker().pick(
            "Auto Flip Ctrl+J", [Pool(retriever, 1, ("auto-flip",))], language=language
        )

        assert hits[0].passage.language == language

    def test_a_page_without_the_language_is_shown_as_it_is(self, tmp_path):
        retriever = LexicalRetriever(
            GuideSource(write_guides(tmp_path)).passages(), Tokenizer()
        )

        hits = PassagePicker().pick(
            "Overdue Guard", [Pool(retriever, 1, ("overdue-guard",))], language="vi"
        )

        assert hits[0].passage.language == "en"


class TestPools:
    def test_every_pool_s_reserved_come_before_any_pool_s_fill(self, tmp_path):
        first = _retriever(tmp_path / "a", {"speaking/README.md": _SAMPLE})
        second = _retriever(
            tmp_path / "b",
            {"typed-accuracy/README.md": _TYPING, "grading-status/README.md": _GRADING},
        )

        hits = PassagePicker().pick(
            "Typing Accuracy grading order",
            [Pool(first, 2), Pool(second, 2, ("typed-accuracy",))],
            language="en",
        )

        assert hits[0].passage.ref.key == "typed-accuracy"


#: The learner's two questions (ADR-069), and what each needs to be answered.
_INTERVIEW = (
    "When I use Interview Speaking, what happens if I enable Typing Accuracy and Overdue "
    "Guard but not Memory Stages?",
    "Khi tôi dùng Interview Speaking, nếu tôi bật Typing Accuracy và Overdue Guard nhưng "
    "không bật Memory Stages thì chuyện gì xảy ra?",
)
_ORDER = (
    "On a mean2word card with Memory Stages, Typing Accuracy and Overdue Guard all on, in "
    "which cases does the grade come from each, and in what order are they applied?",
    "Với thẻ mean2word, khi bật cả Memory Stages, Typing Accuracy và Overdue Guard thì "
    "trường hợp nào điểm đến từ tính năng nào, và chúng được áp dụng theo thứ tự nào?",
)


def _picked(question: str, language: str) -> list[str]:
    from omnia.core.assistant.prompting import ContextBudget

    service = shipped_service()
    verdict = service.guard.check(question)
    named = service._topics.named(verdict.query)
    hits = service.knowledge.pick(
        verdict.query,
        k=ContextBudget().passages,
        named=named.guides,
        language=language,
    )
    return [hit.passage.id for hit in hits]


class TestTheLearnersQuestions:
    @pytest.mark.parametrize(
        ("question", "language"), [(_INTERVIEW[0], "en"), (_INTERVIEW[1], "vi")]
    )
    def test_interview_speaking_without_memory_stages(self, question, language):
        ids = _picked(question, language)

        suffix = f"@{language}"
        # Each feature it names, the grading order its guides point to, and the sample's
        # pieces that answer it: Typing Accuracy does nothing there (the table, piece 2), and
        # an Ask card shows only its question without Memory Stages (When something looks
        # wrong, section 2).
        for expected in (
            "guide:typed-accuracy/README.md#1.0",
            "guide:overdue-guard/README.md#1.0",
            "guide:memory-stages/README.md#1.0",
            "guide:grading-status/README.md#1.0",
            "sample:interview-speaking/guide.md#0.0",
            "sample:interview-speaking/guide.md#0.2",
            "sample:interview-speaking/guide.md#2.0",
        ):
            assert expected + suffix in ids, ids

    @pytest.mark.parametrize(
        ("question", "language"), [(_ORDER[0], "en"), (_ORDER[1], "vi")]
    )
    def test_the_grading_order_of_three_graders(self, question, language):
        ids = _picked(question, language)

        for expected in (
            "guide:typed-accuracy/README.md#1.0",
            "guide:overdue-guard/README.md#1.0",
            "guide:memory-stages/README.md#1.0",
            "guide:grading-status/README.md#1.0",
        ):
            assert f"{expected}@{language}" in ids, ids


class TestTheEvalSet:
    def test_every_item_with_guides_is_shown_each_of_them(self):
        from scripts.evaluation.eval_set import EvalItem

        items = [item for item in EvalItem.load_all() if item.guides]

        assert len(items) >= 4
        for item in items:
            keys = {
                i.split(":", 1)[1].split("/", 1)[0]
                for i in _picked(item.question, item.lang)
            }
            assert set(item.guides) <= keys, (item.id, keys)
