"""The grading-status label speaks the interface language: every word resolved in the payload."""

from __future__ import annotations

from omnia.core.language import i18n
from omnia.core.language.i18n import Text
from omnia.core.reviewer.ease_pipeline import EaseDecision, EaseStep, GraderStatus
from omnia.plugins.grading.settings.grading_status.pill.label import (
    ANSWER,
    QUESTION,
    GradingReport,
)

_OVERDUE = GraderStatus(
    "overdue_guard",
    "Overdue Guard",
    Text("Overdue", "Quá hạn"),
    Text("overdue → Hard", "quá hạn → Hard"),
    Text("12 days late", "Trễ 12 ngày"),
)
_CAPPED = EaseDecision(7, 3, 2, (EaseStep("overdue_guard", 3, 2, False),))


def _payload(report: GradingReport) -> dict:
    return report.payload(position="top_right", compact=False)


class TestInVietnamese:
    def setup_method(self):
        i18n.set_language("vi")

    def test_the_question_side_resolves_each_grader(self):
        payload = _payload(GradingReport(QUESTION, (_OVERDUE,)))

        assert payload["headline"] == "Quá hạn"
        assert payload["title"] == "Chấm điểm trên thẻ này"
        [grader] = payload["graders"]
        assert (grader["name"], grader["state"], grader["reason"]) == (
            "Overdue Guard",
            "quá hạn → Hard",
            "Trễ 12 ngày",
        )

    def test_the_answer_side_names_the_grade_and_who_gave_it(self):
        report = GradingReport(ANSWER, (_OVERDUE,), preview=_CAPPED)
        payload = _payload(report)

        assert payload["headline"] == "→ Hard do Overdue Guard"
        assert payload["title"] == "Thẻ này sẽ được chấm"

    def test_the_last_card_line(self):
        report = GradingReport(
            QUESTION, (_OVERDUE,), last=_CAPPED, last_reason=_OVERDUE.reason
        )
        assert report.last_line() == {
            "text": "Thẻ trước: Hard do Overdue Guard",
            "reason": "Trễ 12 ngày",
        }

    def test_no_grader_and_a_rule_that_steps_aside(self):
        assert _payload(GradingReport(QUESTION, ()))["note"].startswith(
            "Không có tính năng chấm điểm nào"
        )
        measured = EaseDecision(7, 3, 3, yielded=("overdue_guard",))
        [grader] = _payload(GradingReport(ANSWER, (_OVERDUE,), preview=measured))[
            "graders"
        ]
        assert grader["state"] == "nhường: đã có điểm đo được"
        assert grader["tip"] == "Không tác động lên thẻ này."


class TestInEnglish:
    def test_the_same_report_reads_english(self):
        report = GradingReport(ANSWER, (_OVERDUE,), preview=_CAPPED)
        assert _payload(report)["headline"] == "→ Hard by Overdue Guard"
        assert _payload(report)["graders"][0]["reason"] == "12 days late"
