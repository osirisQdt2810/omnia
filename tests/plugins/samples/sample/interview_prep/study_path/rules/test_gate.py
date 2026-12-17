"""The gate: practice waits for learned topics, mock for practiced ones."""

from __future__ import annotations

from omnia.plugins.samples.sample.interview_prep.study_path.rules import PathGate, Role
from omnia.plugins.samples.sample.interview_prep.study_path.topics import (
    TopicPath,
    TopicStatus,
    TopicTree,
)
from tests.plugins.samples.sample.interview_prep.study_path.path_fakes import (
    EVAL,
    RAG,
    RULES,
)


def _tree(
    learn: dict | None = None, practice: dict | None = None, mock: dict | None = None
):
    """``{topic: (secure, total)}`` per role."""
    tree = TopicTree()
    for role, table in (("learn", learn), ("practice", practice), ("mock", mock)):
        for topic, (secure, total) in (table or {}).items():
            for index in range(total):
                tree.add({topic}, role, secure=index < secure, started=index < secure)
    return tree


class TestVerdict:
    def test_practice_needs_every_topic_learned(self):
        gate = PathGate(_tree(learn={RAG: (9, 10), EVAL: (5, 10)}), RULES)

        verdict = gate.verdict({RAG, EVAL}, Role.PRACTICE)

        assert not verdict.ready
        assert verdict.missing == (EVAL,)
        assert verdict.deficit == 4

    def test_practice_opens_once_learned(self):
        gate = PathGate(_tree(learn={RAG: (9, 10)}), RULES)

        assert gate.verdict({RAG}, Role.PRACTICE).ready

    def test_mock_needs_practiced(self):
        gate = PathGate(_tree(learn={RAG: (10, 10)}, practice={RAG: (2, 10)}), RULES)

        verdict = gate.verdict({RAG}, Role.MOCK)

        assert not verdict.ready and verdict.deficit == 7

    def test_no_topics_is_open(self):
        assert PathGate(TopicTree(), RULES).verdict(set(), Role.PRACTICE).ready

    def test_a_topic_no_lesson_reaches_does_not_gate_and_is_reported(self):
        typo = TopicPath.of("llm", "raag")
        gate = PathGate(_tree(learn={RAG: (9, 10)}), RULES)

        verdict = gate.verdict({RAG, typo}, Role.PRACTICE)

        assert verdict.ready and verdict.unmatched == (typo,)

    def test_learn_cards_never_wait(self):
        assert PathGate(TopicTree(), RULES).verdict({RAG}, Role.LEARN).ready

    def test_deficit_sums_over_the_missing_topics(self):
        gate = PathGate(_tree(learn={RAG: (0, 10), EVAL: (8, 10)}), RULES)

        assert gate.verdict({RAG, EVAL}, Role.PRACTICE).deficit == 10


class TestStatus:
    def test_each_status_at_its_boundary(self):
        new = TopicPath.of("new")
        learning = TopicPath.of("learning")
        tree = _tree(
            learn={new: (0, 4), learning: (8, 10), RAG: (9, 10), EVAL: (9, 10)},
            practice={RAG: (9, 10), EVAL: (8, 10)},
            mock={RAG: (0, 1)},
        )
        gate = PathGate(tree, RULES)

        assert gate.status(new) is TopicStatus.NEW
        assert gate.status(learning) is TopicStatus.LEARNING
        assert gate.status(EVAL) is TopicStatus.LEARNED
        assert gate.status(RAG) is TopicStatus.MOCK_READY

    def test_practiced_without_mock_cards(self):
        gate = PathGate(_tree(learn={RAG: (9, 10)}, practice={RAG: (9, 10)}), RULES)

        assert gate.status(RAG) is TopicStatus.PRACTICED


class TestGroupsAtAnyDepth:
    """topic::<track>::<section>::<technique>: a section or track mock waits for all under it."""

    TRACK = TopicPath.of("serving")
    SECTION = TopicPath.of("serving", "rag")
    CHUNKING = TopicPath.of("serving", "rag", "chunking")
    RERANK = TopicPath.of("serving", "rag", "rerank")
    BATCHING = TopicPath.of("serving", "batching", "paged")

    def test_a_section_mock_waits_for_every_technique_practiced(self):
        gate = PathGate(
            _tree(practice={self.CHUNKING: (10, 10), self.RERANK: (8, 10)}), RULES
        )

        verdict = gate.verdict({self.SECTION}, Role.MOCK)

        # 18 of 20 is the section's 90 %, yet rerank alone is short of its own 90 %
        assert not verdict.ready and verdict.missing == (self.SECTION,)
        assert verdict.deficit == 1
        assert not gate.practiced(self.SECTION) and gate.practiced(self.CHUNKING)

    def test_it_opens_once_each_technique_is_through(self):
        gate = PathGate(
            _tree(practice={self.CHUNKING: (9, 10), self.RERANK: (9, 10)}), RULES
        )

        assert gate.verdict({self.SECTION}, Role.MOCK).ready

    def test_a_track_mock_waits_for_every_section(self):
        tree = _tree(
            practice={
                self.CHUNKING: (10, 10),
                self.RERANK: (10, 10),
                self.BATCHING: (3, 10),
            }
        )
        gate = PathGate(tree, RULES)

        verdict = gate.verdict({self.TRACK}, Role.MOCK)

        assert not verdict.ready and verdict.deficit == 6
        assert gate.status(self.SECTION) is TopicStatus.PRACTICED
        assert gate.status(self.TRACK) is not TopicStatus.PRACTICED

    def test_a_topic_without_cards_of_the_kind_does_not_hold_its_group(self):
        # batching has lessons but no practice yet: it does not keep the track's mock waiting
        tree = _tree(
            learn={self.BATCHING: (0, 5)},
            practice={self.CHUNKING: (10, 10), self.RERANK: (10, 10)},
        )

        assert PathGate(tree, RULES).verdict({self.TRACK}, Role.MOCK).ready

    def test_five_levels_deep(self):
        deep = TopicPath.of("a", "b", "c", "d", "e")
        gate = PathGate(_tree(learn={deep: (9, 10)}), RULES)

        assert (
            gate.learned(TopicPath.of("a"))
            and gate.verdict({deep}, Role.PRACTICE).ready
        )
