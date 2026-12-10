"""Overdue Guard explains itself in the interface language, in whole sentences."""

from __future__ import annotations

from omnia.core.language import i18n
from omnia.core.reviewer.ease_pipeline import GradeSource
from omnia.plugins.grading.overdue_guard.detection.rule import OverdueRule

_RULE = OverdueRule(
    ratio=0.8,
    min_days=2,
    force_again_after_days=7,
    trusted=frozenset({GradeSource.TYPED}),
)


class TestInVietnamese:
    def setup_method(self):
        i18n.set_language("vi")

    def test_an_overdue_card_capped_to_hard(self):
        status = _RULE.status("overdue_guard", "Overdue Guard", 10, 12, 5)

        assert (status.label, status.state) == ("Quá hạn", "quá hạn → Hard")
        assert status.reason == (
            "Trễ 12 ngày với interval 10 ngày: điểm không do đo đạc bị hạ xuống Hard."
        )

    def test_a_late_hard_capped(self):
        status = _RULE.status(
            "overdue_guard", "Overdue Guard", 10, 12, 5, capped_days=4
        )

        assert status.state == "Hard: 5 ngày → 4 ngày"
        assert status.reason == (
            "Trễ 12 ngày với interval 10 ngày: điểm không do đo đạc bị hạ xuống Hard, và "
            "Hard chờ 4 ngày thay vì 5 ngày."
        )

    def test_an_untrusted_measured_grade(self):
        status = _RULE.status(
            "overdue_guard",
            "Overdue Guard",
            10,
            12,
            30,
            source=GradeSource.CHOICE,
            capped_days=12,
        )

        assert status.reason == (
            "Trễ 12 ngày với interval 10 ngày; một lựa chọn hoặc bài kiểm tra không thuộc "
            "loại câu trả lời đáng tin: Good bị hạ xuống Hard, và Hard chờ 12 ngày thay vì "
            "30 ngày."
        )

    def test_a_trusted_measurement(self):
        status = _RULE.status(
            "overdue_guard", "Overdue Guard", 10, 12, 30, source=GradeSource.TYPED
        )

        assert status.state == "giữ điểm đo Good"
        assert status.reason == (
            "Trễ 12 ngày với interval 10 ngày; đo từ câu trả lời gõ, loại câu trả lời đáng "
            "tin: bạn vẫn nhớ sau thời gian trễ, nên điểm được giữ."
        )

    def test_escalated_to_again(self):
        status = _RULE.status("overdue_guard", "Overdue Guard", 10, 12, 9)

        assert status.state == "quá hạn → Again"
        assert "Hard vẫn chờ tới 9 ngày (quá 7 ngày), nên thành Again." in status.reason

    def test_a_card_on_time(self):
        status = _RULE.status("overdue_guard", "Overdue Guard", 10, 0, 0)

        assert status.state == "chưa quá hạn"
        assert status.reason == "Đúng hạn; thẻ tính là quá hạn khi trễ từ 8 ngày."


class TestInEnglish:
    def test_the_escalation_sentence(self):
        status = _RULE.status("overdue_guard", "Overdue Guard", 10, 12, 9)
        assert status.reason == (
            "12 days late on a 10-day interval: a grade nothing measured is lowered to "
            "Hard, and Hard would still wait 9 days (over 7), so Again."
        )
