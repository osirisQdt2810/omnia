"""One sweep end to end on a fake collection: Learning Quiz learns, Interview Speaking waits."""

from __future__ import annotations

from omnia.plugins.samples.sample.shared_features.study_path.decks import DeckLayout
from omnia.plugins.samples.sample.shared_features.study_path.rules import (
    DailyBudget,
    Role,
)
from omnia.plugins.samples.sample.shared_features.study_path.sweep import (
    SweepJob,
    SweepSetup,
)
from tests.plugins.samples.sample.shared_features.study_path.path_fakes import (
    RULES,
    TODAY,
    FakePathCollection,
)

STAGES = {Role.LEARN: "1 Learn", Role.PRACTICE: "2 Practice", Role.MOCK: "3 Mock"}


def _setup(**budgets) -> SweepSetup:
    return SweepSetup(
        entries={
            "Learning Quiz": ("learn", {}),
            "Interview Speaking": ("practice", {"Mock": "mock"}),
        },
        rules=RULES,
        layout=DeckLayout("", STAGES),
        budgets={
            Role.PRACTICE: DailyBudget(budgets.get("practice", 3)),
            Role.MOCK: DailyBudget(budgets.get("mock", 1)),
        },
    )


def _collection(secure_lessons: int) -> FakePathCollection:
    col = FakePathCollection()
    col.add_model("Learning Quiz", ["Quiz"])
    col.add_model("Interview Speaking", ["Ask", "Order", "Mock"])
    for i in range(10):
        col.add(100 + i, 100 + i, "Learning Quiz", ctype=2 if i < secure_lessons else 0)
    col.secure = {100 + i for i in range(secure_lessons)}
    col.add(1, 1, "Interview Speaking", 0, due=5)  # Ask
    col.add(2, 1, "Interview Speaking", 1, due=6)  # Order
    col.add(3, 3, "Interview Speaking", 2, due=7)  # a mock note
    return col


class TestASweep:
    def test_an_unlearned_topic_locks_practice_and_mock(self):
        col = _collection(secure_lessons=2)
        job = SweepJob(_setup())

        job.run(col)

        assert sorted(job.plan.lock) == [1, 2, 3]
        assert all(col.queue_of(cid) == -1 for cid in (1, 2, 3))
        assert job.report.payload()["state"] == "live"
        assert job.news == []

    def test_a_learned_topic_opens_practice_and_spends_the_cap(self):
        col = _collection(secure_lessons=2)
        SweepJob(_setup()).run(col)
        col.secure = {100 + i for i in range(9)}
        for i in range(9):
            col.rows[100 + i]["type"] = 2
        col.calls.clear()
        job = SweepJob(_setup())

        job.run(col)

        assert sorted(job.plan.release) == [1, 2]
        assert col.queue_of(1) == 0 and col.custom(1) == {"omsp": "u"}
        assert col.queue_of(3) == -1  # the mock waits for practice
        assert job.budgets[Role.PRACTICE] == DailyBudget(3, TODAY, 1)
        assert [str(line) for line in job.news] == ["Practice open: rag (+1)"]

    def test_a_second_sweep_writes_nothing(self):
        col = _collection(secure_lessons=2)
        SweepJob(_setup()).run(col)
        col.calls.clear()

        SweepJob(_setup()).run(col)

        assert [c for c in col.calls if c[0] != "search"] == []

    def test_no_note_type_in_play_reports_empty(self):
        col = FakePathCollection()

        job = SweepJob(_setup())
        job.run(col)

        assert job.report.payload()["state"] == "empty"
