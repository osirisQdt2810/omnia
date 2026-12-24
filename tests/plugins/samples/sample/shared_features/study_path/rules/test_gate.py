"""The gate: practice waits for learned topics, mock for practiced ones."""

from __future__ import annotations

import pytest

from omnia.plugins.samples.sample.shared_features.study_path.rules import PathGate, Role
from omnia.plugins.samples.sample.shared_features.study_path.topics import (
    TopicPath,
    TopicStatus,
    TopicTree,
)
from tests.plugins.samples.sample.shared_features.study_path.path_fakes import (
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


def _two_stage(tree: TopicTree) -> PathGate:
    return PathGate(tree, RULES, mock_waits_on=Role.LEARN)


class TestATwoStagePath:
    """ADR-128: no card practices, so a Mock card waits for the lessons themselves."""

    def test_a_mock_waits_for_its_topics_lessons(self):
        gate = _two_stage(_tree(learn={RAG: (5, 10)}, mock={RAG: (0, 1)}))

        verdict = gate.verdict({RAG}, Role.MOCK)

        assert not verdict.ready
        assert (verdict.missing, verdict.deficit) == ((RAG,), 4)
        assert gate.gating(RAG, Role.MOCK) == (5, 10, RULES.learned_share)

    def test_it_opens_once_they_are_learned(self):
        gate = _two_stage(_tree(learn={RAG: (9, 10)}, mock={RAG: (0, 1)}))

        assert gate.verdict({RAG}, Role.MOCK).ready
        assert gate.ready(RAG, Role.MOCK) and gate.deficit(RAG, Role.MOCK) == 0

    def test_a_section_mock_waits_for_every_topic_under_it(self):
        llm = TopicPath.of("llm")
        gate = _two_stage(_tree(learn={RAG: (10, 10), EVAL: (3, 10)}))

        verdict = gate.verdict({llm}, Role.MOCK)

        assert not verdict.ready and verdict.missing == (llm,)

    def test_a_topic_with_no_lessons_does_not_hold_the_mock(self):
        assert _two_stage(_tree(mock={RAG: (0, 1)})).verdict({RAG}, Role.MOCK).ready

    def test_what_each_role_waits_on(self):
        gate = _two_stage(TopicTree())

        assert gate.mock_waits_on is Role.LEARN
        assert gate.waits_on(Role.MOCK, RAG) is Role.LEARN
        assert gate.waits_on(Role.PRACTICE, RAG) is Role.LEARN

    def test_a_learned_topic_with_mock_cards_is_mock_ready(self):
        gate = _two_stage(
            _tree(learn={RAG: (9, 10), EVAL: (9, 10)}, mock={RAG: (0, 1)})
        )

        assert gate.status(RAG) is TopicStatus.MOCK_READY
        assert gate.status(EVAL) is TopicStatus.LEARNED

    def test_one_still_learning_is_learning(self):
        gate = _two_stage(_tree(learn={RAG: (2, 10)}, mock={RAG: (0, 1)}))

        assert gate.status(RAG) is TopicStatus.LEARNING


#: Three-stage regression table: (learn, practice, mock cards) at RAG, then what the gate says
#: of a practice note and a mock note tagged RAG, and RAG's status. The rules of ADR-107,
#: unchanged by ADR-128.
_THREE_STAGE = [
    ((0, 10), (0, 0), 0, (False, 9), (True, 0), TopicStatus.NEW),
    ((5, 10), (0, 10), 1, (False, 4), (False, 9), TopicStatus.LEARNING),
    ((9, 10), (0, 10), 1, (True, 0), (False, 9), TopicStatus.LEARNED),
    ((9, 10), (8, 10), 1, (True, 0), (False, 1), TopicStatus.LEARNED),
    ((9, 10), (9, 10), 0, (True, 0), (True, 0), TopicStatus.PRACTICED),
    ((9, 10), (9, 10), 1, (True, 0), (True, 0), TopicStatus.MOCK_READY),
    ((0, 0), (9, 10), 1, (True, 0), (True, 0), TopicStatus.MOCK_READY),
    ((10, 10), (0, 0), 1, (True, 0), (True, 0), TopicStatus.LEARNED),
]


class TestAThreeStagePathIsUnchanged:
    """``mock_waits_on`` defaults to practice: every verdict is what it was before paths."""

    def test_practice_is_the_default(self):
        gate = PathGate(TopicTree(), RULES)

        assert gate.mock_waits_on is Role.PRACTICE
        assert gate.waits_on(Role.MOCK, RAG) is Role.PRACTICE

    @pytest.mark.parametrize(
        ("learn", "practice", "mocks", "practice_note", "mock_note", "status"),
        _THREE_STAGE,
    )
    def test_the_regression_table(
        self, learn, practice, mocks, practice_note, mock_note, status
    ):
        tree = _tree(learn={RAG: learn}, practice={RAG: practice})
        for _ in range(mocks):
            tree.add({RAG}, "mock")
        for gate in (
            PathGate(tree, RULES),
            PathGate(tree, RULES, mock_waits_on=Role.PRACTICE),
        ):
            for role, (ready, deficit) in (
                (Role.PRACTICE, practice_note),
                (Role.MOCK, mock_note),
            ):
                verdict = gate.verdict({RAG}, role)
                assert (verdict.ready, verdict.deficit) == (ready, deficit), role
            assert gate.status(RAG) is status
            assert gate.ready(RAG, Role.MOCK) is gate.practiced(RAG)


#: An IELTS-like bundle path: Reading has lessons and Exams and nothing practices; Speaking has
#: one card the learner set to practice, which makes the whole path three-stage.
READING = TopicPath.of("reading", "tfng")
SPEAKING = TopicPath.of("speaking", "part1")


def _bundle_path(tree: TopicTree) -> PathGate:
    return PathGate(tree, RULES, mock_falls_back_to_lessons=True)


def _ielts(reading_secure: int = 0) -> TopicTree:
    return _tree(
        learn={READING: (reading_secure, 10), SPEAKING: (10, 10)},
        practice={SPEAKING: (0, 1)},
        mock={READING: (0, 1), SPEAKING: (0, 1)},
    )


class TestABundlePathFallsBackToLessons:
    """ADR-128: on a bundle's path, a Mock on a topic nothing practices waits on its lessons,
    even once another topic's card practices."""

    def test_a_reading_exam_with_no_lesson_secure_stays_locked(self):
        gate = _bundle_path(_ielts())

        verdict = gate.verdict({READING}, Role.MOCK)

        assert not verdict.ready
        assert (verdict.missing, verdict.unmatched, verdict.deficit) == (
            (READING,),
            (),
            9,
        )
        assert gate.gating(READING, Role.MOCK) == (0, 10, RULES.learned_share)
        assert gate.waits_on(Role.MOCK, READING) is Role.LEARN

    def test_it_opens_once_its_lessons_are_learned(self):
        gate = _bundle_path(_ielts(reading_secure=9))

        assert gate.verdict({READING}, Role.MOCK).ready
        assert gate.status(READING) is TopicStatus.MOCK_READY

    def test_a_topic_that_practices_still_waits_on_practice(self):
        gate = _bundle_path(_ielts(reading_secure=9))

        verdict = gate.verdict({SPEAKING}, Role.MOCK)

        assert not verdict.ready and verdict.deficit == 1
        assert gate.waits_on(Role.MOCK, SPEAKING) is Role.PRACTICE

    def test_a_group_mock_waits_on_each_topics_own_kind(self):
        both = TopicPath.of("ielts")
        tree = _tree(
            learn={TopicPath.of("ielts", "reading"): (0, 10)},
            practice={TopicPath.of("ielts", "speaking"): (1, 1)},
        )

        assert not _bundle_path(tree).verdict({both}, Role.MOCK).ready
        # The default path reads the practice alone, as it always has.
        assert PathGate(tree, RULES).verdict({both}, Role.MOCK).ready

    def test_the_default_path_lets_that_exam_through_as_before(self):
        gate = PathGate(_ielts(), RULES)

        verdict = gate.verdict({READING}, Role.MOCK)

        assert verdict.ready and verdict.unmatched == (READING,)
        assert gate.waits_on(Role.MOCK, READING) is Role.PRACTICE

    @pytest.mark.parametrize(
        ("learn", "practice", "mocks", "practice_note", "mock_note", "status"),
        [row for row in _THREE_STAGE if row[1] != (0, 0)],
    )
    def test_a_topic_that_practices_reads_the_regression_table(
        self, learn, practice, mocks, practice_note, mock_note, status
    ):
        tree = _tree(learn={RAG: learn}, practice={RAG: practice})
        for _ in range(mocks):
            tree.add({RAG}, "mock")
        gate = _bundle_path(tree)

        for role, (ready, deficit) in (
            (Role.PRACTICE, practice_note),
            (Role.MOCK, mock_note),
        ):
            verdict = gate.verdict({RAG}, role)
            assert (verdict.ready, verdict.deficit) == (ready, deficit), role
        assert gate.status(RAG) is status
