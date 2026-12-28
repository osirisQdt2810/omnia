"""Where the work is: one bar that goes forward, and the steps done and to come."""

from __future__ import annotations

from tests.gui import aqt_stubs  # noqa: F401  (installs the stubs)

from omnia.core.language.i18n import Text  # isort: skip
from omnia.gui.shell.kit.maker import WorkPlan, WorkStep  # isort: skip

READ, HEAR, CUT = (
    Text("Reading", "Đọc"),
    Text("Hearing", "Nghe"),
    Text("Cutting", "Cắt"),
)


def _plan() -> WorkPlan:
    return WorkPlan(
        [
            WorkStep(Text("Lines", "Câu"), (READ, HEAR), 3),
            WorkStep(Text("Clips", "Đoạn"), (CUT,), 1),
        ],
        {CUT: Text("Clip {at} of {total}", "Đoạn {at}/{total}")},
    )


def _states(shown):
    return [step["state"] for step in shown["steps"]]


class TestWorkPlan:
    def test_before_anything_is_said(self):
        shown = _plan().start("Starting…")

        assert (shown["said"], shown["share"], shown["moving"]) == (
            "Starting…",
            0,
            True,
        )
        assert _states(shown) == ["now", "later"]

    def test_a_stage_nobody_can_measure_moves_and_says_itself(self):
        shown = _plan().at(READ, 0, 0)

        assert (shown["said"], shown["moving"]) == ("Reading", True)

    def test_the_bar_is_of_the_whole_and_never_goes_back(self):
        plan = _plan()

        assert plan.at(READ, 1, 2)["share"] == 0.375
        # The second stage of a step starts from nothing.
        assert plan.at(HEAR, 0, 4)["share"] == 0.375
        cut = plan.at(CUT, 1, 2)
        assert cut["share"] == 0.875 and _states(cut) == ["done", "now"]
        assert plan.at(HEAR, 4, 4)["share"] == 0.875

    def test_the_sentence_names_the_one_at_hand(self):
        plan = _plan()

        assert plan.at(CUT, 0, 2)["said"] == "Clip 1 of 2"
        assert plan.at(CUT, 2, 2)["said"] == "Clip 2 of 2"

    def test_a_stage_no_step_knows_still_says_itself(self):
        shown = _plan().at(Text("Tidying", "Dọn"), 0, 0)

        assert shown["said"] == "Tidying" and _states(shown) == ["now", "later"]
