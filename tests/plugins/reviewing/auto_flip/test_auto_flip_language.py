"""Auto Flip's grader status reads in the interface language, in whole sentences."""

from __future__ import annotations

from omnia.core.language import i18n
from omnia.plugins.reviewing.auto_flip.timing.delays import FlipState


def _state(**overrides) -> FlipState:
    values = dict(
        active=True,
        deck_enabled=True,
        flips_question=True,
        question_ms=3000,
        answer_ms=2500,
    )
    values.update(overrides)
    return FlipState(**values)


class TestInVietnamese:
    def setup_method(self):
        i18n.set_language("vi")

    def test_the_timed_flow(self):
        status = _state().status("auto_flip", "Auto Flip")
        assert (status.label, status.state) == ("Tự lật Good", "sẽ chấm Good")
        assert status.reason == (
            "Lật câu hỏi sau 3 s, rồi đáp án được chấm Good sau 2.5 s. Nhấn Enter để hủy."
        )

    def test_paused(self):
        status = _state(active=False).status("auto_flip", "Auto Flip")
        assert (status.label, status.state) == ("Tự lật", "tạm dừng (Ctrl+J)")


class TestInEnglish:
    def test_semi_auto_flow_is_unchanged(self):
        status = _state(flips_question=False).status("auto_flip", "Auto Flip")
        assert status.reason == (
            "You flip the question; the answer is graded Good after 2.5 s. Enter cancels."
        )
