"""Typing Accuracy's grader status reads in the interface language."""

from __future__ import annotations

from omnia.core.language import i18n
from omnia.plugins.grading.typed_accuracy.scoring.comparison import GradingBands


def _status(**kwargs):
    return GradingBands().status("typed_accuracy", "Typing Accuracy", **kwargs)


class TestInVietnamese:
    def setup_method(self):
        i18n.set_language("vi")

    def test_before_the_answer(self):
        status = _status(has_typing_box=True, ratio=None)
        assert (status.label, status.state) == ("Gõ", "đang bật")
        assert status.reason == "Câu trả lời bạn gõ sẽ quyết định điểm (mốc đạt 70%)."

    def test_once_measured(self):
        status = _status(has_typing_box=True, ratio=0.5)
        assert status.state == "đã đo: Hard"
        assert status.reason == "Gõ đúng 50%; điểm này thay cho nút bạn nhấn."

    def test_without_a_typing_box(self):
        status = _status(has_typing_box=False, ratio=None)
        assert status.state == "không áp dụng"
