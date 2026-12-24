"""The unlock toast: one line per topic and role, in both languages."""

from __future__ import annotations

from omnia.plugins.samples.sample.shared_features.study_path.report import UnlockNews
from omnia.plugins.samples.sample.shared_features.study_path.rules import (
    PathPlan,
    PathSnapshot,
    Role,
)
from omnia.plugins.samples.sample.shared_features.study_path.topics import TopicPath
from tests.plugins.samples.sample.shared_features.study_path.path_fakes import card

RAG = TopicPath.of("llm", "RAG-basics")


def _snapshot(*notes: int) -> PathSnapshot:
    return PathSnapshot(
        cards=tuple(card(note=n, topics=frozenset({RAG})) for n in notes)
    )


class TestUnlockNews:
    def test_practice_lines_count_notes_per_topic(self):
        plan = PathPlan(released_notes={Role.PRACTICE: [1, 2]})

        (line,) = UnlockNews().lines(plan, _snapshot(1, 2))

        assert str(line) == "Practice open: RAG basics (+2)"
        assert line.vi == "Đã mở luyện tập: RAG basics (+2)"

    def test_mock_lines_after_practice(self):
        plan = PathPlan(released_notes={Role.MOCK: [3], Role.PRACTICE: [1]})

        lines = UnlockNews().lines(plan, _snapshot(1, 3))

        assert [str(line) for line in lines] == [
            "Practice open: RAG basics (+1)",
            "Mock ready: RAG basics",
        ]

    def test_nothing_opened_says_nothing(self):
        assert UnlockNews().lines(PathPlan(), _snapshot(1)) == []

    def test_a_note_without_topics_reads_your_notes(self):
        snapshot = PathSnapshot(cards=(card(note=1, topics=frozenset()),))
        plan = PathPlan(released_notes={Role.PRACTICE: [1]})

        (line,) = UnlockNews().lines(plan, snapshot)

        assert "your notes" in str(line) and "các note của bạn" in line.vi
