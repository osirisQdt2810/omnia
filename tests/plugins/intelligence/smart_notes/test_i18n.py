"""Smart Notes speaks the interface language wherever Python hands the page its words.

The page's own static text and its ``t()`` pairs are held to their Vietnamese by
``tests/i18n``. What that scan cannot see is text Python BUILDS for the page — the tools
catalog (labels, descriptions, param titles, the cloze format names), the "Random voice"
choices and the risk banner of a user tool — which is resolved when the dialog opens. These pin
that it is: in Vietnamese the payload carries the Vietnamese, and the stored values (the tool
names, the choice tokens) do not move.
"""

from __future__ import annotations

import logging

import pytest

from omnia.core.language import i18n
from omnia.core.language.i18n import Text, tr
from omnia.gui.intelligence.smart_notes.document import build_smart_notes_html
from omnia.plugins.intelligence.smart_notes.engine.tools import (
    ToolContext,
    risky_operations,
)
from omnia.plugins.intelligence.smart_notes.engine.tools.registry import tools_catalog
from omnia.plugins.intelligence.smart_notes.engine.voice.voice_pick import (
    random_voice_catalog,
)
from omnia.plugins.intelligence.smart_notes.toolbox.cloze import FORMATS


@pytest.fixture
def vietnamese():
    """Omnia speaking Vietnamese for one test (the autouse fixture resets it to English)."""
    i18n.set_language("vi")


def _catalog() -> dict[str, dict]:
    ctx = ToolContext(providers=None, detector=None, logger=logging.getLogger("t"))
    return {entry["name"]: entry for entry in tools_catalog(ctx)}


class TestTheToolsCatalog:
    def test_a_builtin_tool_reads_in_vietnamese(self, vietnamese):
        cloze = _catalog()["cloze_audio"]

        assert cloze["label"] == "Cloze âm thanh"
        assert cloze["description"].startswith("Đọc một câu")

    def test_its_params_read_in_vietnamese_and_keep_their_values(self, vietnamese):
        props = _catalog()["cloze"]["params_schema"]["properties"]

        assert props["mask"]["title"] == "Cách ẩn từ"
        assert props["word_field"]["title"] == "Field chứa từ"
        assert props["mask"]["enum_labels"][0] == "Cloze của Anki — {{c1::word}}"
        # The stored tokens are config, never words: they stay exactly what was saved.
        assert props["mask"]["enum"] == list(FORMATS)

    def test_in_english_nothing_changes(self):
        props = _catalog()["cloze"]["params_schema"]["properties"]

        assert _catalog()["cloze"]["label"] == "Cloze"
        assert props["word_field"]["title"] == "Field with the word"
        assert type(props["word_field"]["title"]) is str  # resolved, not a Text

    def test_the_schema_pydantic_caches_is_left_alone(self, vietnamese):
        from omnia.plugins.intelligence.smart_notes.toolbox.cloze import ClozeParams

        _catalog()

        assert (
            ClozeParams.schema()["properties"]["mask"]["title"]
            == "How the word is hidden"
        )


class TestWhatElsePythonWritesForThePage:
    def test_a_random_voice_choice_reads_in_vietnamese(self, vietnamese):
        entries = random_voice_catalog(["edge_tts"])["edge_tts"]

        vi = next(e for e in entries if e["value"] == "random:vi")
        assert vi["label"].startswith("Giọng ngẫu nhiên (")

    def test_a_tools_reach_reads_in_vietnamese(self, vietnamese):
        assert risky_operations("import subprocess\n") == [
            "chạy chương trình khác trên máy tính của bạn"
        ]

    def test_the_page_is_built_in_the_language_it_will_show(self, vietnamese):
        html = build_smart_notes_html(dark=False)

        assert 'window.__OMNIA_LANG = "vi";' in html
        assert 'data-vi-aria-label="Field gốc"' in html


class TestMessagesKeepEnglishUnderneath:
    """A message raised or recorded as a pair logs English and reads in the learner's language."""

    def test_the_batch_summary_reads_in_vietnamese(self, vietnamese):
        from omnia.plugins.intelligence.smart_notes.generation.batch import BatchSummary

        message = BatchSummary(processed=3, failed=1, cancelled=True).message()

        assert message == "Đã hủy — Đã xử lý 3 note, 1 lỗi."

    def test_the_batch_summary_in_english_is_unchanged(self):
        from omnia.plugins.intelligence.smart_notes.generation.batch import BatchSummary

        assert BatchSummary(processed=1).message() == "Processed 1 note(s)."

    def test_an_exhausted_chain_names_each_tool_in_vietnamese(self, vietnamese):
        from omnia.plugins.intelligence.smart_notes.engine.tools.pipeline import (
            ToolAttempt,
            summarize_attempts,
        )

        summary = summarize_attempts(
            (
                ToolAttempt("cloze", "empty"),
                ToolAttempt("ai", "error", Text("HTTP 401", "HTTP 401 (sai key)")),
            )
        )

        # A pair: English underneath (logs, clipper replies), Vietnamese where it is shown.
        assert summary == "cloze: the tool ran but produced nothing; ai: HTTP 401"
        assert tr(summary) == (
            "cloze: công cụ đã chạy nhưng không tạo ra gì; ai: HTTP 401 (sai key)"
        )

    def test_an_exhausted_chain_logs_english_and_shows_vietnamese(self, vietnamese):
        from omnia.core.intelligence.providers import ProviderError
        from omnia.core.language.i18n import message_of, text_of
        from omnia.plugins.intelligence.smart_notes.engine.tools.pipeline import (
            ToolAttempt,
            ToolChainError,
        )

        cause = ProviderError(Text("quota exceeded", "hết hạn mức"))
        error = ToolChainError(
            (ToolAttempt("ai", "error", text_of(cause), error=cause),)
        )

        assert str(error) == "ai: quota exceeded"
        assert message_of(error) == "ai: hết hạn mức"

    def test_the_batch_summary_names_a_failed_field_in_vietnamese(self, vietnamese):
        from omnia.plugins.intelligence.smart_notes.engine.tools.pipeline import (
            ToolAttempt,
            summarize_attempts,
        )
        from omnia.plugins.intelligence.smart_notes.generation.batch.summary import (
            _example,
        )

        reason = summarize_attempts((ToolAttempt("cloze", "not_applicable"),))

        assert _example("Def", reason) == (
            "Def — cloze: công cụ không áp dụng cho field này"
        )

    def test_a_transfer_error_logs_english_and_shows_vietnamese(self, vietnamese):
        from omnia.core.language.i18n import message_of
        from omnia.plugins.intelligence.smart_notes.transfer.bundle import (
            BundleError,
            parse_bundle,
        )

        with pytest.raises(BundleError) as caught:
            parse_bundle("[]")

        assert str(caught.value) == "This file does not contain an Omnia bundle."
        assert message_of(caught.value) == "Tệp này không chứa gói thiết lập của Omnia."

    def test_a_prompt_syntax_error_reads_in_vietnamese_only_at_the_page(
        self, vietnamese
    ):
        from omnia.core.language.i18n import tr
        from omnia.plugins.intelligence.smart_notes.engine.interpolation import (
            validate_brace_syntax,
        )

        (error,) = validate_brace_syntax("{{Word")

        # English underneath: the same list is quoted back to the model on a retry.
        assert str(error).startswith("Unclosed '{{'")
        assert tr(error).startswith("'{{' chưa đóng")
