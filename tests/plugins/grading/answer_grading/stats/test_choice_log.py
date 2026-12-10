"""The log of choices and quizzes graded, and what the Choice tab reads (ADR-094)."""

from __future__ import annotations

import itertools
import sqlite3

import pytest

from omnia.core.reviewer.answer_events import CHOICE, QUIZ, AnswerEvent
from omnia.plugins.grading.answer_grading.stats import store as store_mod
from omnia.plugins.grading.answer_grading.stats.choice_log import ChoiceAnswerLog


class _DbAdapter:
    """Expose a ``sqlite3`` connection through Anki's ``.execute`` / ``.scalar`` surface."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn

    def execute(self, sql: str, *args: object) -> list:
        return self._conn.execute(sql, args).fetchall()

    def scalar(self, sql: str, *args: object):
        row = self._conn.execute(sql, args).fetchone()
        return row[0] if row else None


_DECKS = [(1, "Words"), (2, "Words::Verbs"), (3, "Other")]
_NAMES = {10: "Vocabulary", 20: "Quiz"}


@pytest.fixture
def log(monkeypatch):
    clock = itertools.count(1000, step=10)
    monkeypatch.setattr(store_mod, "now_ms", lambda: next(clock))
    import omnia.plugins.grading.answer_grading.stats.choice_log as choice_mod

    monkeypatch.setattr(choice_mod, "now_ms", lambda: next(clock))
    return ChoiceAnswerLog(
        _DbAdapter(sqlite3.connect(":memory:")),
        deck_provider=lambda: list(_DECKS),
        note_type_names=lambda: dict(_NAMES),
    )


def _all(log: ChoiceAnswerLog, did: int = 1, subdecks: bool = False) -> dict:
    return log.query(did, subdecks, 0, 10**18)


class TestChoiceAnswerLog:
    def test_an_empty_log(self, log):
        assert _all(log) == {
            "answers": 0,
            "accuracy": 0.0,
            "median_ms": 0,
            "kinds": {"choice": 0, "quiz": 0},
            "by_note_type": [],
        }

    def test_accuracy_median_and_the_split(self, log):
        log.insert(1, 1, 1, 10, AnswerEvent(1, CHOICE, 1, 1, 2000))
        log.insert(2, 1, 1, 10, AnswerEvent(2, CHOICE, 0, 1, 4000))
        log.insert(3, 1, 1, 20, AnswerEvent(3, QUIZ, 3, 4, 12_000))

        data = _all(log)

        assert data["answers"] == 3
        assert data["accuracy"] == pytest.approx(100 * 4 / 6)
        assert data["median_ms"] == 3000  # per question: 2000, 4000, 3000
        assert data["kinds"] == {"choice": 2, "quiz": 1}

    def test_a_row_per_note_type_most_answers_first(self, log):
        log.insert(1, 1, 1, 20, AnswerEvent(1, QUIZ, 1, 2, 4000))
        log.insert(2, 1, 1, 10, AnswerEvent(2, CHOICE, 1, 1, 1000))
        log.insert(3, 1, 1, 10, AnswerEvent(3, CHOICE, 1, 1, 3000))
        log.insert(4, 1, 1, 99, AnswerEvent(4, CHOICE, 0, 1, 500))

        rows = _all(log)["by_note_type"]

        assert [row["note_type"] for row in rows] == ["Vocabulary", "Quiz", "99"]
        assert rows[0] == {
            "note_type": "Vocabulary",
            "answers": 2,
            "accuracy": 100.0,
            "median_ms": 2000,
        }

    def test_nothing_asked_is_not_counted(self, log):
        log.insert(1, 1, 1, 20, AnswerEvent(1, QUIZ, 0, 0, 0))

        assert _all(log)["answers"] == 0

    def test_the_deck_and_its_subdecks(self, log):
        log.insert(1, 1, 1, 10, AnswerEvent(1, CHOICE, 1, 1, 1000))
        log.insert(2, 2, 2, 10, AnswerEvent(2, CHOICE, 1, 1, 1000))
        log.insert(3, 3, 3, 10, AnswerEvent(3, CHOICE, 1, 1, 1000))

        assert _all(log)["answers"] == 1
        assert _all(log, subdecks=True)["answers"] == 2

    def test_the_window(self, log):
        log.insert(1, 1, 1, 10, AnswerEvent(1, CHOICE, 1, 1, 1000))  # stamped 1000

        assert log.query(1, False, 0, 1000)["answers"] == 0
        assert log.query(1, False, 1000, 1001)["answers"] == 1
