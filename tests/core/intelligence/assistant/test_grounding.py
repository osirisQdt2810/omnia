"""What one answer is grounded in: every named guide, its code, the learner's templates and notes.

The learner's two questions (ADR-069) are pinned here on the shipped guides and Omnia's own
code, in English and Vietnamese: each must be shown the guides AND the code that answer it.
"""

from __future__ import annotations

import pytest

from omnia.core.intelligence.assistant.answering.prompting import ContextBudget
from omnia.core.intelligence.assistant.collection import (
    CollectionContext,
    CollectionIndex,
)
from omnia.core.intelligence.assistant.guard import ScopeVerdict, Verdict
from omnia.core.intelligence.assistant.knowledge import Passage, SourceRef
from omnia.core.intelligence.assistant.knowledge.retrieval import Tokenizer
from tests.core.intelligence.assistant.collection.stub_view import StubRepo, StubView
from tests.core.intelligence.assistant.corpus import shipped_service

_INTERVIEW = (
    "When I use Interview Speaking, what happens if I enable Answer Grading and Overdue "
    "Guard but not Memory Stages?",
    "Khi tôi dùng Interview Speaking, nếu tôi bật Answer Grading và Overdue Guard nhưng "
    "không bật Memory Stages thì chuyện gì xảy ra?",
)
#: The Interview Speaking guide's pieces that answer it: its setup step and its grading table.
_INTERVIEW_PIECES = {
    "en": (
        "sample:interview-speaking/guide.md#0.2",
        "sample:interview-speaking/guide.md#0.8",
    ),
    "vi": (
        "sample:interview-speaking/guide.md#0.2",
        "sample:interview-speaking/guide.md#0.7",
    ),
}
_ORDER = (
    "On a mean2word card with Memory Stages, Answer Grading and Overdue Guard all on, in "
    "which cases does the grade come from each, and in what order are they applied?",
    "Với thẻ mean2word, khi bật cả Memory Stages, Answer Grading và Overdue Guard thì "
    "trường hợp nào điểm đến từ tính năng nào, và chúng được áp dụng theo thứ tự nào?",
)
_GRADERS = (
    "plugins/grading/answer_grading",
    "plugins/grading/overdue_guard",
    "plugins/reviewing/memory_stage",
)


def _passages(question: str, language: str, *, code: bool = True, collection=None):
    service = shipped_service(code=code)
    verdict = service.guard.check(question)
    grounding = service.grounding
    named = grounding._topics.named(verdict.query)
    return grounding.passages(
        verdict.query, named, collection, language, ContextBudget()
    )


def _ids(hits) -> list[str]:
    return [hit.passage.id for hit in hits]


def _code_paths(hits) -> list[str]:
    return [h.passage.ref.path for h in hits if h.passage.ref.kind == "code"]


class TestInterviewSpeakingWithoutMemoryStages:
    @pytest.mark.parametrize(
        ("question", "language"), [(_INTERVIEW[0], "en"), (_INTERVIEW[1], "vi")]
    )
    def test_each_named_guide_and_the_sample_s_answering_pieces(
        self, question, language
    ):
        ids = _ids(_passages(question, language))

        # Each feature it names, the grading order its guides point to, and the sample's
        # pieces that answer it: its setup step (which graders to turn on, and that an Ask
        # card shows only its question without Memory Stages) and the grading table (under the
        # cards' timeline: who grades what). The pieces are cut by length, so their numbers
        # differ by language.
        for expected in (
            "guide:answer-grading/README.md#1.0",
            "guide:overdue-guard/README.md#1.0",
            "guide:memory-stages/README.md#1.0",
            "guide:grading-status/README.md#1.0",
            *_INTERVIEW_PIECES[language],
        ):
            assert f"{expected}@{language}" in ids, ids

    @pytest.mark.parametrize(
        ("question", "language"), [(_INTERVIEW[0], "en"), (_INTERVIEW[1], "vi")]
    )
    def test_each_named_feature_s_code(self, question, language):
        paths = _code_paths(_passages(question, language))

        for package in _GRADERS:
            assert any(path.startswith(package) for path in paths), (package, paths)


class TestTheGradingOrder:
    @pytest.mark.parametrize(
        ("question", "language"), [(_ORDER[0], "en"), (_ORDER[1], "vi")]
    )
    def test_each_grader_s_guide_and_grading_status(self, question, language):
        ids = _ids(_passages(question, language))

        for expected in (
            "guide:answer-grading/README.md#1.0",
            "guide:overdue-guard/README.md#1.0",
            "guide:memory-stages/README.md#1.0",
            "guide:grading-status/README.md#1.0",
        ):
            assert f"{expected}@{language}" in ids, ids

    @pytest.mark.parametrize(
        ("question", "language"), [(_ORDER[0], "en"), (_ORDER[1], "vi")]
    )
    def test_each_grader_s_code_and_the_ease_pipeline(self, question, language):
        paths = _code_paths(_passages(question, language))

        assert any(
            path.startswith("core/reviewer/ease_pipeline/") for path in paths
        ), paths
        for package in _GRADERS:
            assert any(path.startswith(package) for path in paths), (package, paths)

    def test_the_assistant_s_own_code_is_never_a_source(self):
        paths = _code_paths(_passages(_ORDER[0], "en"))

        assert not [
            p
            for p in paths
            if p.startswith(("core/intelligence/assistant", "gui/shell/assistant"))
        ]


class TestTheEvalSet:
    def test_every_item_with_guides_is_shown_each_of_them(self):
        from scripts.evaluation.eval_set import EvalItem

        items = [item for item in EvalItem.load_all() if item.guides]

        assert len(items) >= 4
        for item in items:
            hits = _passages(item.question, item.lang, code=False)
            keys = {h.passage.ref.key for h in hits}
            assert set(item.guides) <= keys, (item.id, keys)


def _collection(*, include_cards: bool, view=None) -> CollectionContext:
    view = view or StubView()
    return CollectionContext.create(
        lambda fn: fn(view),
        repo=StubRepo(),
        registry={},
        include_cards=include_cards,
        index=CollectionIndex(Tokenizer()),
    )


class TestTheLearnersCollection:
    def test_a_card_template_question_gets_that_template(self):
        hits = _passages(
            "What does the back of my mean2word card show?",
            "en",
            code=False,
            collection=_collection(include_cards=False),
        )

        templates = [h.passage for h in hits if h.passage.ref.kind == "template"]
        assert templates, _ids(hits)
        assert templates[0].ref.key == "Vocabulary Plus"
        assert templates[0].ref.title == "mean2word › Back"

    def test_the_grading_question_gets_the_mean2word_template_too(self):
        hits = _passages(_ORDER[0], "en", collection=_collection(include_cards=False))

        titles = [h.passage.ref.title for h in hits if h.passage.ref.kind == "template"]
        assert any(title.startswith("mean2word") for title in titles), titles

    def test_notes_need_include_card_contents(self):
        question = "Show me an example note of my Vocabulary Plus cards"

        off = _passages(
            question, "en", code=False, collection=_collection(include_cards=False)
        )
        on = _passages(
            question, "en", code=False, collection=_collection(include_cards=True)
        )

        assert not [h for h in off if h.passage.ref.kind == "note"]
        notes = [h.passage for h in on if h.passage.ref.kind == "note"]
        assert notes and {n.ref.key for n in notes} == {"Vocabulary Plus"}

    def test_a_question_about_a_feature_never_reads_the_notes(self):
        view = StubView()

        _passages(
            "How do I pause Auto Flip?",
            "en",
            code=False,
            collection=_collection(include_cards=True, view=view),
        )

        assert not any(c.startswith(("stamps", "note rows")) for c in view.calls)

    @pytest.mark.parametrize(
        "question",
        ["How do I go back to the previous card in Auto Flip?", "Đổi màu thẻ thế nào?"],
    )
    def test_back_or_colour_alone_asks_for_no_template(self, question):
        assert _collection(include_cards=False).pools(question) == []

    @pytest.mark.parametrize(
        "question",
        ["What is on the back side of my cards?", "Mẫu thẻ của tôi hiện gì ở mặt sau?"],
    )
    def test_a_question_about_a_card_s_sides_asks_for_templates(self, question):
        assert len(_collection(include_cards=False).pools(question)) == 1

    def test_a_question_about_a_feature_reads_no_template_or_note(self):
        hits = _passages(
            "How do I pause Auto Flip?",
            "en",
            code=False,
            collection=_collection(include_cards=True),
        )

        assert not [h for h in hits if h.passage.ref.kind in ("template", "note")]


class TestCitable:
    def test_code_a_template_and_a_note_carry_what_the_model_read(self):
        service = shipped_service(code=True)
        question = "What does the back of my mean2word card show with Answer Grading?"
        grounded = service.grounding.ground(
            question,
            verdict=ScopeVerdict(Verdict.IN_SCOPE, 1.0, 1.0, 1, 1, question),
            history=(),
            setup=None,
            live_facts=None,
            collection=_collection(include_cards=False),
            language="en",
            canary="c",
        )

        kinds = {c.ref.kind: c for c in grounded.allowed.values()}
        assert {"guide", "code", "template"} <= set(kinds), kinds
        for kind in ("code", "template"):
            citation = kinds[kind]
            assert citation.text and grounded.support[citation.marker] == [
                citation.text
            ]
        assert kinds["guide"].text == ""
        assert all(ref.kind in ("guide", "sample") for ref in grounded.suggestions)


class TestTemplateSources:
    def test_a_long_template_is_checked_and_shown_only_as_far_as_it_was_read(self):
        from dataclasses import replace

        from omnia.core.intelligence.assistant.collection import TemplateText
        from tests.core.intelligence.assistant.collection.stub_view import (
            VOCAB_TEMPLATES,
        )

        long = TemplateText("mean2word", 1, front="{{Meaning}}", back="x " * 2000)
        view = StubView(
            templates=[
                replace(VOCAB_TEMPLATES, templates=(long,)),
                *StubView().templates[1:],
            ]
        )
        question = "What does the back of my mean2word card show?"
        budget = ContextBudget()
        grounded = shipped_service().grounding.ground(
            question,
            verdict=ScopeVerdict(Verdict.IN_SCOPE, 1.0, 1.0, 1, 1, question),
            history=(),
            setup=None,
            live_facts=None,
            collection=_collection(include_cards=False, view=view),
            language="en",
            canary="c",
            budget=budget,
        )

        [back] = [
            c for c in grounded.allowed.values() if c.ref.title == "mean2word › Back"
        ]
        assert len(back.text) == budget.passage_chars
        assert grounded.support[back.marker] == [back.text]


class TestTheCardOnTheScreen:
    @pytest.mark.parametrize("words", [500, 6000])
    def test_all_of_it_the_model_read_can_be_cited(self, words):
        """A note cut to fit the model's window too: an answer from its end is no invention."""
        ref = SourceRef("note", "V", "601", 0, "Tides", "V")
        card = Passage("note:601", ref, "", "tides " * words)
        question = "What does the passage say about tides?"
        grounded = shipped_service().grounding.ground(
            question,
            verdict=ScopeVerdict(
                Verdict.IN_SCOPE, 1.0, 0.0, 0, 0, question, language_hits=1, card=True
            ),
            history=(),
            setup=None,
            live_facts=None,
            collection=None,
            language="en",
            canary="c",
            budget=ContextBudget.own_knowledge(),
            card=card,
        )

        read = grounded.prompt.sources[0].passage.text
        assert read in grounded.prompt.text()
        assert grounded.support["S1"] == [read] == [grounded.allowed["S1"].text]
        assert (read == card.text) is (words == 500)


class TestSuggestions:
    def test_two_pieces_of_one_section_are_offered_once(self):
        # Two pieces of Voice Answer's How-to-use section rank for it.
        question = (
            "Voice Answer hoạt động như thế nào? Ghi âm, so sánh với cụm từ khóa và chấm "
            "điểm ra sao?"
        )
        service = shipped_service()
        grounded = service.grounding.ground(
            question,
            verdict=service.guard.check(question),
            history=(),
            setup=None,
            live_facts=None,
            collection=None,
            language="vi",
            canary="c",
            budget=ContextBudget.agent(),
            tools="guides",
        )

        refs = [slot.passage.ref for slot in grounded.prompt.sources]
        assert len(set(refs)) < len(
            refs
        )  # the prompt carries two pieces of one section
        assert len(set(grounded.suggestions)) == len(grounded.suggestions)
        assert set(grounded.suggestions) == {
            ref for ref in refs if ref.kind in ("guide", "sample")
        }
