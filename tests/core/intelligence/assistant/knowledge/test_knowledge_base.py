"""The index over every passage: rebuilt only when a source changed."""

from __future__ import annotations

from omnia.core.intelligence.assistant.knowledge import GuideSource
from omnia.core.intelligence.assistant.knowledge.knowledge_base import KnowledgeBase
from omnia.core.intelligence.assistant.knowledge.retrieval import Tokenizer
from tests.core.intelligence.assistant.corpus import write_guides


class _Counting:
    def __init__(self, inner):
        self.inner = inner
        self.reads = 0
        self.mark = "1"

    def passages(self):
        self.reads += 1
        return self.inner.passages()

    def fingerprint(self):
        return self.mark


class TestBuild:
    def test_an_unchanged_source_is_not_read_again(self, tmp_path):
        source = _Counting(GuideSource(write_guides(tmp_path)))
        knowledge = KnowledgeBase([source], Tokenizer())

        assert knowledge.ensure_built() is True
        assert knowledge.ensure_built() is False
        assert source.reads == 1

    def test_a_changed_fingerprint_rebuilds(self, tmp_path):
        source = _Counting(GuideSource(write_guides(tmp_path)))
        knowledge = KnowledgeBase([source], Tokenizer())
        knowledge.ensure_built()

        source.mark = "2"

        assert knowledge.ensure_built() is True and source.reads == 2

    def test_search_builds_on_first_use(self, tmp_path):
        knowledge = KnowledgeBase([GuideSource(write_guides(tmp_path))], Tokenizer())

        hits = knowledge.search("Overdue Guard", k=1)

        assert hits and knowledge.passage(hits[0].passage.id) == hits[0].passage

    def test_no_guides_is_empty(self, tmp_path):
        from omnia.core.language.guides import GuideCatalog

        knowledge = KnowledgeBase(
            [GuideSource(GuideCatalog(tmp_path / "none"))], Tokenizer()
        )

        assert knowledge.empty and knowledge.search("anything", k=3) == []


class TestStats:
    def test_coverage_is_high_for_guide_words_and_zero_for_others(self, tmp_path):
        knowledge = KnowledgeBase([GuideSource(write_guides(tmp_path))], Tokenizer())

        inside = knowledge.stats("Auto Flip question timer")
        outside = knowledge.stats("pasta recipe")

        assert inside.coverage == 1.0 and inside.top > 0
        assert outside.coverage == 0.0 and outside.top == 0.0
        assert outside.words == ("pasta", "recipe")

    def test_an_unknown_word_weighs_the_most(self, tmp_path):
        knowledge = KnowledgeBase([GuideSource(write_guides(tmp_path))], Tokenizer())

        mixed = knowledge.stats("Auto Flip lasagna")

        assert 0.0 < mixed.coverage < 2 / 3


class TestPassages:
    def test_a_passage_is_given_in_the_language_asked_when_its_page_has_it(
        self, tmp_path
    ):
        knowledge = KnowledgeBase([GuideSource(write_guides(tmp_path))], Tokenizer())
        english = knowledge.search("question timer Ctrl+J", k=1)[0].passage

        vietnamese = knowledge.passage(english.id, "vi")
        overdue = knowledge.search("Overdue Guard caps", k=1)[0].passage

        assert vietnamese is not None and vietnamese.language == "vi"
        assert vietnamese.chunk == english.chunk
        assert knowledge.passage(overdue.id, "vi") == overdue  # no translation
        assert knowledge.passage("nowhere", "vi") is None

    def test_a_word_the_guides_never_use_is_the_rarest(self, tmp_path):
        knowledge = KnowledgeBase([GuideSource(write_guides(tmp_path))], Tokenizer())

        assert knowledge.rarity("lasagna") > knowledge.rarity("timer") > 0
