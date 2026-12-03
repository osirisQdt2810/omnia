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

from omnia.core import i18n
from omnia.gui.smart_notes.html import build_smart_notes_html
from omnia.plugins.smart_notes.engine.tools import ToolContext, risky_operations
from omnia.plugins.smart_notes.engine.tools.cloze import FORMATS
from omnia.plugins.smart_notes.engine.tools.registry import tools_catalog
from omnia.plugins.smart_notes.engine.voice_pick import random_voice_catalog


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

        assert props["mask"]["title"] == "Định dạng"
        assert props["word_field"]["title"] == "Field từ"
        assert props["mask"]["enum_labels"][0] == "Cloze của Anki — {{c1::word}}"
        # The stored tokens are config, never words: they stay exactly what was saved.
        assert props["mask"]["enum"] == list(FORMATS)

    def test_in_english_nothing_changes(self):
        props = _catalog()["cloze"]["params_schema"]["properties"]

        assert _catalog()["cloze"]["label"] == "Cloze"
        assert props["word_field"]["title"] == "Word Field"
        assert type(props["word_field"]["title"]) is str  # resolved, not a Text

    def test_the_schema_pydantic_caches_is_left_alone(self, vietnamese):
        from omnia.plugins.smart_notes.engine.tools.cloze import ClozeParams

        _catalog()

        assert ClozeParams.schema()["properties"]["mask"]["title"] == "Format"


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
        assert 'data-vi="Field gốc"' in html
