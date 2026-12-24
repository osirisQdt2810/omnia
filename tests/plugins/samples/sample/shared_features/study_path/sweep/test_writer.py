"""The writer: one undo step, no suspension without a mark, holds checked at write time."""

from __future__ import annotations

import pytest

from omnia.core.components.services import CardHolds, HoldMark
from omnia.plugins.samples.sample.shared_features.study_path.rules import PathPlan
from omnia.plugins.samples.sample.shared_features.study_path.sweep import (
    HOLD,
    UNDO_LABEL,
    PathWriter,
)
from tests.plugins.samples.sample.shared_features.study_path.path_fakes import (
    FakePathCollection,
)


@pytest.fixture
def col() -> FakePathCollection:
    col = FakePathCollection()
    col.add_model("Speak", ["Ask"])
    return col


class TestApply:
    def test_locks_and_releases_in_one_named_step(self, col):
        col.add(1, 1, "Speak")
        col.add(2, 2, "Speak", custom={"omsp": "l"}, queue=-1)
        plan = PathPlan(lock=[1], release=[2], unsuspend=[2])

        PathWriter().apply(col, plan, join_step=None)

        assert col.custom(1) == {"omsp": "l"} and col.queue_of(1) == -1
        assert col.custom(2) == {"omsp": "u"} and col.queue_of(2) == 0
        assert col.names() == ["undo_entry", "update", "suspend", "unsuspend", "merge"]
        assert col.calls[0] == ("undo_entry", UNDO_LABEL)

    def test_joins_the_answer_still_on_top(self, col):
        col.add(1, 1, "Speak")
        step = col.answered(42)

        PathWriter().apply(col, PathPlan(lock=[1]), join_step=step)

        assert "undo_entry" not in col.names() and ("merge", 42) in col.calls

    def test_an_empty_plan_writes_nothing(self, col, monkeypatch):
        import sys
        import types

        module = types.ModuleType("anki.collection")
        module.OpChanges = lambda: "empty"
        monkeypatch.setitem(sys.modules, "anki.collection", module)

        assert PathWriter().apply(col, PathPlan(), join_step=None) == "empty"
        assert col.calls == []

    def test_no_room_for_the_mark_changes_nothing(self, col):
        col.add(1, 1, "Speak", custom={"pad": "x" * 88})
        plan = PathPlan(lock=[1])

        PathWriter().apply(col, plan, join_step=None)

        assert col.queue_of(1) == 0 and plan.lock == []

    def test_keeps_other_keys(self, col):
        col.add(1, 1, "Speak", custom={"v": 3})

        PathWriter().apply(col, PathPlan(lock=[1]), join_step=None)

        assert col.custom(1) == {"v": 3, "omsp": "l"}


class TestHoldsAtWriteTime:
    @pytest.fixture(autouse=True)
    def _memory_stage(self):
        CardHolds.declare(HoldMark("memory_stage", "omwl", "locked"))
        yield
        CardHolds.withdraw("memory_stage")

    def test_a_card_held_elsewhere_keeps_its_suspension(self, col):
        col.add(1, 1, "Speak", custom={"omsp": "l", "omwl": "locked"}, queue=-1)
        plan = PathPlan(release=[1], unsuspend=[1])

        PathWriter().apply(col, plan, join_step=None)

        assert col.queue_of(1) == -1 and col.custom(1)["omsp"] == "u"
        assert plan.unsuspend == []

    def test_clear_all_unsuspends_only_what_only_we_held(self, col):
        col.add(1, 1, "Speak", custom={"omsp": "l"}, queue=-1)
        col.add(2, 2, "Speak", custom={"omsp": "l", "omwl": "locked"}, queue=-1)
        col.add(3, 3, "Speak", custom={"omsp": "u"})
        col.add(4, 4, "Speak", queue=-1)  # the learner's

        PathWriter().clear_all(col)

        assert col.queue_of(1) == 0 and col.custom(1) == {}
        assert col.queue_of(2) == -1 and col.custom(2) == {"omwl": "locked"}
        assert col.custom(3) == {}
        assert col.queue_of(4) == -1


class TestTheHold:
    def test_is_the_lock_mark(self):
        assert HoldMark("study_path", "omsp", "l") == HOLD
