"""The learner's order of the graders and rules (ADR-094)."""

from __future__ import annotations

from omnia.core.language import i18n
from omnia.core.reviewer.ease_pipeline import GraderSlot, GradeSource
from omnia.plugins.grading.settings.grading_status.ordering import (
    GraderOrder,
    OrderRow,
)

_TYPED = frozenset({GradeSource.TYPED, GradeSource.CHOICE})
_SLOTS = (
    GraderSlot("auto_flip", 0, 0, False),
    GraderSlot("answer_grading", 100, 100, True, measures=_TYPED),
    GraderSlot(
        "voice_answer", 105, 105, True, measures=frozenset({GradeSource.SPOKEN})
    ),
    GraderSlot("overdue_guard", 200, 200, True, rule=True),
)
_NAMES = {
    "answer_grading": "Answer Grading",
    "voice_answer": "Voice Answer",
    "overdue_guard": "Overdue Guard",
}


def _order(slots=_SLOTS) -> GraderOrder:
    return GraderOrder(slots, _NAMES)


class TestRows:
    def test_graders_and_rules_in_order_without_the_describers(self):
        assert _order().rows() == [
            OrderRow(
                "answer_grading", "Answer Grading", False, ("choice", "typed"), 100, 100
            ),
            OrderRow("voice_answer", "Voice Answer", False, ("spoken",), 105, 105),
            OrderRow("overdue_guard", "Overdue Guard", True, (), 200, 200),
        ]

    def test_a_note_types_own_order_reorders_the_rows(self):
        order = _order().with_overrides({"voice_answer": 90, "answer_grading": "x"})

        assert order.ids() == ["voice_answer", "answer_grading", "overdue_guard"]
        assert order.rows()[0].priority == 90


class TestMoved:
    def test_distinct_values_on_todays_scale_and_the_rule_keeps_its_place(self):
        moved = _order().moved(["voice_answer", "answer_grading", "overdue_guard"])

        assert moved == {
            "voice_answer": 100,
            "answer_grading": 105,
            "overdue_guard": 200,
        }

    def test_a_rule_moved_first_is_numbered_before_the_graders(self):
        moved = _order().moved(["overdue_guard", "answer_grading", "voice_answer"])

        assert moved == {
            "overdue_guard": 100,
            "answer_grading": 105,
            "voice_answer": 110,
        }

    def test_an_id_with_no_row_is_skipped(self):
        moved = _order().moved(["gone", "answer_grading", "auto_flip"])

        assert moved == {"answer_grading": 100}


class TestWarnings:
    def test_none_for_the_default_order(self):
        assert _order().warnings(_order().ids()) == []

    def test_a_rule_first_names_both_graders(self):
        warnings = _order().warnings(
            ["overdue_guard", "answer_grading", "voice_answer"]
        )

        assert warnings == [
            "Overdue Guard runs before Answer Grading, Voice Answer: on an overdue card "
            "the measured grade replaces the capped one, so the card loses its protection."
        ]

    def test_in_vietnamese(self):
        i18n.set_language("vi")
        [warning] = _order().warnings(["overdue_guard", "voice_answer"])

        assert i18n.tr(warning).startswith("Overdue Guard chạy trước Voice Answer")


class TestReset:
    def test_it_stores_nothing(self):
        assert GraderOrder.reset() == {}
