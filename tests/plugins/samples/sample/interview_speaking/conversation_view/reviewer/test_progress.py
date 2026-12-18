"""Each note's progress: its cards' reviews and recall, and what Study Path says while it runs."""

from __future__ import annotations

import time
import types

import pytest

from omnia.core.components import services
from omnia.core.system import anki_compat
from omnia.plugins.samples.sample.interview_speaking.conversation_view.reviewer.progress import (
    STUDY_PATH,
    ProgressReader,
)
from omnia.plugins.samples.sample.interview_speaking.conversation_view.transcript import (
    LEARNING,
    NEW,
    SECURE,
    Topic,
)


def _card(reps: int, stability: float = 0.0, days_ago: float = 0.0):
    return types.SimpleNamespace(
        reps=reps,
        type=2 if reps else 0,
        memory_state=types.SimpleNamespace(stability=stability) if stability else None,
        last_review_time=time.time() - days_ago * 86_400 if reps else 0,
        decay=0.5,
    )


@pytest.fixture
def notes(monkeypatch):
    found = {
        1: types.SimpleNamespace(cards=lambda: [_card(0), _card(0)]),
        2: types.SimpleNamespace(cards=lambda: [_card(3, 10.0, 0), _card(2, 4.0, 4)]),
        3: types.SimpleNamespace(cards=lambda: [_card(5, 30.0, 1)]),
    }
    monkeypatch.setattr(anki_compat, "get_note_or_none", found.get)
    return found


class _Path:
    def note_states(self, note_ids):
        return {
            3: {
                "state": "secure",
                "locked": False,
                "missing": [],
                "topics": [{"key": "a::b", "label": "b", "learnDeck": "D::1 Learn"}],
            },
            1: {
                "state": "locked",
                "locked": True,
                "missing": [{"label": "b", "needed": 2}],
                "topics": [],
            },
        }


class TestProgressReader:
    def test_without_study_path_the_cards_say_new_or_learning_and_r(self, notes):
        found = ProgressReader().read([1, 2, 9])

        assert set(found) == {1, 2}
        assert (found[1].state, found[1].recall) == (NEW, None)
        assert found[2].state == LEARNING
        # The lower R of its two studied cards: S = 4 days, reviewed 4 days ago.
        assert found[2].recall == pytest.approx(0.9, abs=0.01)
        assert not found[2].locked and found[2].topics == ()

    def test_study_path_adds_secure_locks_and_topics(self, notes):
        services.provide(STUDY_PATH, _Path())
        try:
            found = ProgressReader().read([1, 3])
        finally:
            services.revoke(STUDY_PATH)

        assert found[3].state == SECURE
        assert found[3].topics == (Topic("a::b", "b", "D::1 Learn"),)
        assert (found[1].state, found[1].locked, found[1].waits_for) == (
            NEW,
            True,
            (("b", 2),),
        )

    def test_a_failing_study_path_costs_only_its_part(self, notes):
        class _Broken:
            def note_states(self, _ids):
                raise RuntimeError("boom")

        services.provide(STUDY_PATH, _Broken())
        try:
            found = ProgressReader().read([2])
        finally:
            services.revoke(STUDY_PATH)

        assert found[2].state == LEARNING and not found[2].locked
