"""A cited paragraph must say what its sources say (EN and VI)."""

from __future__ import annotations

from omnia.core.assistant.guard import SupportCheck
from omnia.core.assistant.retrieval import Tokenizer

_SOURCE_EN = (
    "Auto Flip shows the answer after a delay, then presses Good after a second delay. "
    "Pause it with Ctrl+J."
)
_SOURCE_VI = (
    "Auto Flip hiện đáp án sau một khoảng chờ, rồi bấm Good. Tạm dừng bằng Ctrl+J."
)


def _check() -> SupportCheck:
    return SupportCheck(Tokenizer())


class TestSupported:
    def test_a_paragraph_that_says_what_the_source_says_passes(self):
        assert _check().supported(
            "Auto Flip shows the answer after a delay and then presses Good. [S1]",
            [_SOURCE_EN],
        )

    def test_a_real_citation_on_an_invented_claim_fails(self):
        assert not _check().supported(
            "Auto Flip uploads your collection to the cloud every night and emails a "
            "weekly report to your teacher. [S1]",
            [_SOURCE_EN],
        )

    def test_a_vietnamese_paragraph_passes_against_its_sections_vietnamese(self):
        assert _check().supported(
            "Auto Flip hiện đáp án sau một khoảng chờ rồi bấm Good. [S1]",
            [_SOURCE_EN, _SOURCE_VI],
        )

    def test_a_vietnamese_invention_fails(self):
        assert not _check().supported(
            "Auto Flip gửi email báo cáo hằng tuần cho giáo viên và xóa thẻ cũ. [S1]",
            [_SOURCE_EN, _SOURCE_VI],
        )

    def test_a_very_short_paragraph_passes_on_its_citation(self):
        assert _check().supported("Yes, it does. [S1]", [_SOURCE_EN])

    def test_the_share_is_measured_without_the_markers(self):
        assert _check().share("Pause Auto Flip [S1][F]", [_SOURCE_EN]) == 1.0


class TestAPageWithNoTranslation:
    def test_a_faithful_vietnamese_answer_on_an_english_only_page_passes(self):
        from tests.conftest import REPO_ROOT

        kokoro = (REPO_ROOT / "docs/guidance/kokoro/README.md").read_text(
            encoding="utf-8"
        )

        assert _check().supported(
            "Kokoro là giọng đọc tiếng Anh tự nhiên chạy ngay trên máy tính của bạn, "
            "dùng cho âm thanh của Smart Notes; cài nó trong Runtime cục bộ. [S1]",
            [kokoro],
        )

    def test_a_vietnamese_invention_on_an_english_only_page_still_fails(self):
        assert not _check().supported(
            "Auto Flip gửi email báo cáo cho Google, Microsoft, Facebook và Twitter "
            "mỗi đêm lúc 3 giờ. [S1]",
            [_SOURCE_EN],
        )
