"""Overdue Guard explains itself in the interface language, in whole sentences."""

from __future__ import annotations

from omnia.core.language import i18n
from omnia.plugins.grading.overdue_guard.detection.rule import OverdueRule

_RULE = OverdueRule(ratio=0.8, min_days=2, force_again_after_days=7)


class TestInVietnamese:
    def setup_method(self):
        i18n.set_language("vi")

    def test_an_overdue_card_capped_to_hard(self):
        status = _RULE.status("overdue_guard", "Overdue Guard", 10, 12, 5)

        assert (status.label, status.state) == ("Quá hạn", "quá hạn → Hard")
        assert status.reason == (
            "Trễ 12 ngày với interval 10 ngày: điểm không do đo đạc bị hạ xuống Hard."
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
    def test_the_sentence_is_unchanged(self):
        status = _RULE.status("overdue_guard", "Overdue Guard", 10, 12, 9)
        assert status.reason == (
            "12 days late on a 10-day interval: a grade nothing measured is capped to "
            "Hard, and Hard would still wait 9 days (over 7), so Again."
        )
