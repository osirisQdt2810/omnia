"""A cited paragraph must say what its sources say (EN and VI)."""

from __future__ import annotations

from omnia.core.intelligence.assistant.guard import SupportCheck
from omnia.core.intelligence.assistant.knowledge.retrieval import Tokenizer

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


#: An English-only page (a page with no translation, such as the server contract): the words a
#: Vietnamese answer shares with it are the ones written the same in both languages.
_ENGLISH_ONLY = (
    "# Kokoro voices\n\n## How to use\n\nNatural English voices for Smart Notes audio, made on "
    "your computer.\n\n1. **Install the runtime.** AI settings → Native runtimes → switch on "
    "**Kokoro (English neural, local)**. About 1.5 GB.\n2. **Pick it for a sound field.** Set "
    "the sound row's Provider to kokoro and choose a Voice, such as af_heart.\n"
)


class TestAPageWithNoTranslation:
    def test_a_faithful_vietnamese_answer_on_an_english_only_page_passes(self):
        assert _check().supported(
            "Kokoro là giọng đọc tiếng Anh tự nhiên chạy ngay trên máy tính của bạn, "
            "dùng cho âm thanh của Smart Notes; cài nó trong Runtime cục bộ. [S1]",
            [_ENGLISH_ONLY],
        )

    def test_a_vietnamese_invention_on_an_english_only_page_still_fails(self):
        assert not _check().supported(
            "Auto Flip gửi email báo cáo cho Google, Microsoft, Facebook và Twitter "
            "mỗi đêm lúc 3 giờ. [S1]",
            [_SOURCE_EN],
        )


#: A piece of English code that quotes the odd accented word in an example, as Omnia's does.
_CODE = (
    "Tier 1 of the spoken-answer check: key-phrase coverage, offline and model-free. The "
    "default check, because it needs nothing: no runtime, no key, no network. It compares "
    "WORDS, not meaning. 1. Both texts are normalised (Unicode NFC, case-folded, punctuation "
    'dropped) into words of any script ("tiết kiệm", "économie"). In English contractions '
    "are joined, stopwords are dropped and every word is reduced to a crude stem, so "
    '"invested" matches "investing". 2. Each key phrase is covered when at least threshold '
    "of its content words appear in the transcript, in any order: speech reorders. 3. "
    "Separately, the share of the model answer's content words the transcript used."
)


class TestAVietnameseParagraphCitingCode:
    def test_it_is_measured_on_the_words_it_shares_with_the_code(self):
        assert _check().supported(
            "Mỗi cụm từ khóa (key phrase) được tính là đã nói khi ít nhất một tỷ lệ "
            "threshold các từ nội dung (content words) của nó xuất hiện trong transcript, "
            "theo bất kỳ thứ tự nào. [S6]",
            [_CODE],
        )

    def test_an_invention_still_fails(self):
        assert not _check().supported(
            "Voice Answer gửi bản ghi âm cho giáo viên, upload cloud backup và email "
            "report mỗi tuần. [S6]",
            [_CODE],
        )
