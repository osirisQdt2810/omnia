"""Every path swept at once (ADR-128): Interview Prep three-stage, an IELTS-like bundle two-stage."""

from __future__ import annotations

from omnia.plugins.samples.sample.shared_features.study_path.decks import DeckLayout
from omnia.plugins.samples.sample.shared_features.study_path.rules import (
    DailyBudget,
    Role,
)
from omnia.plugins.samples.sample.shared_features.study_path.sweep import (
    SweepJob,
    SweepRound,
    SweepSetup,
)
from tests.plugins.samples.sample.shared_features.study_path.path_fakes import (
    RULES,
    TODAY,
    FakePathCollection,
)

_STAGES = {Role.LEARN: "1 Learn", Role.PRACTICE: "2 Practice", Role.MOCK: "3 Mock"}
_TFNG = "topic::reading::tfng"


def _setup(entries, mock_waits_on: Role = Role.PRACTICE) -> SweepSetup:
    return SweepSetup(
        entries=entries,
        rules=RULES,
        layout=DeckLayout("", _STAGES),
        budgets={Role.PRACTICE: DailyBudget(3), Role.MOCK: DailyBudget(1)},
        mock_waits_on=mock_waits_on,
    )


def _round() -> SweepRound:
    interview = {
        "Learning Quiz": ("learn", {}),
        "Interview Speaking": ("practice", {"Mock": "mock"}),
    }
    reading = {"IELTS Reading": ("learn", {"Exam": "mock"})}
    return SweepRound(
        {
            "": SweepJob(_setup(interview)),
            "ielts": SweepJob(_setup(reading, Role.LEARN)),
        }
    )


def _collection(secure_reading: int = 0) -> FakePathCollection:
    """Ten unlearned lessons and an Interview note with its Mock; ten Reading paragraphs
    (``secure_reading`` of them secure) and one Reading Exam, on another topic."""
    col = FakePathCollection()
    col.add_model("Learning Quiz", ["Quiz"])
    col.add_model("Interview Speaking", ["Ask", "Order", "Mock"])
    col.add_model("IELTS Reading", ["Gist", "Exam"])
    col.add_model("Basic", ["Card 1"])
    for i in range(10):
        col.add(100 + i, 100 + i, "Learning Quiz")
        ctype = 2 if i < secure_reading else 0
        col.add(200 + i, 200 + i, "IELTS Reading", 0, tags=_TFNG, ctype=ctype)
    col.secure = {200 + i for i in range(secure_reading)}
    col.add(1, 1, "Interview Speaking", 0, due=5)  # Ask
    col.add(3, 3, "Interview Speaking", 2, due=7)  # a Mock note
    col.add(300, 300, "IELTS Reading", 1, tags=_TFNG, due=9)  # an Exam note
    return col


class TestOneRound:
    def test_each_path_plans_on_its_own_rules_and_writes_once(self):
        col = _collection()
        swept = _round()

        swept.run(col)

        interview, reading = swept.jobs[""], swept.jobs["ielts"]
        assert sorted(interview.plan.lock) == [1, 3]
        assert reading.plan.lock == [300]  # its Exam waits on the paragraphs
        assert sorted(swept.plan.lock) == [1, 3, 300]
        assert col.names().count("undo_entry") == 1
        assert {job.report.payload()["state"] for job in (interview, reading)} == {
            "live"
        }

    def test_a_two_stage_mock_opens_once_its_lessons_are_learned(self):
        col = _collection(secure_reading=9)
        swept = _round()

        swept.run(col)

        reading = swept.jobs["ielts"]
        assert reading.plan.release == [300] and col.queue_of(300) == 0
        assert col.custom(300) == {"omsp": "u"}
        assert reading.budgets[Role.MOCK] == DailyBudget(1, TODAY, 1)
        assert [str(line) for line in reading.news] == ["Mock ready: tfng"]
        assert reading.report.payload()["stages"] == 2
        # Interview Prep's Mock still waits for practice, on its own path.
        assert col.queue_of(3) == -1
        assert swept.jobs[""].report.payload()["stages"] == 3

    def test_a_second_round_writes_nothing(self):
        """Neither path takes the other's marked cards for strays."""
        col = _collection()
        _round().run(col)
        col.calls.clear()

        _round().run(col)

        assert [c for c in col.calls if c[0] != "search"] == []

    def test_a_mark_no_path_plays_is_cleared_once(self):
        col = _collection()
        col.add(400, 400, "Basic", queue=-1, custom={"omsp": "l"})
        swept = _round()

        swept.run(col)

        assert swept.plan.clear.count(400) == 1
        assert swept.jobs[""].plan.clear == [400]
        assert swept.jobs["ielts"].plan.clear == []
        assert col.custom(400) == {} and col.queue_of(400) == 0

    def test_our_marks_are_looked_for_once_a_round(self, monkeypatch):
        col = _collection()
        searched: list = []
        find = col.find_cards
        monkeypatch.setattr(
            col, "find_cards", lambda query: searched.append(query) or find(query)
        )

        _round().run(col)

        assert [q for q in searched if q.startswith("has-cd:")] == ["has-cd:omsp"]

    def test_one_path_alone_writes_what_its_own_sweep_would(self):
        interview = {
            "Learning Quiz": ("learn", {}),
            "Interview Speaking": ("practice", {"Mock": "mock"}),
        }
        alone, rounded = _collection(), _collection()

        SweepJob(_setup(interview)).run(alone)
        SweepRound({"": SweepJob(_setup(interview))}).run(rounded)

        assert rounded.calls == alone.calls
