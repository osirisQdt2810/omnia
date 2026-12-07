"""Tests for the overview's status lines: each plugin's own, asked safely.

What each line SAYS is its plugin's (``tests/plugins/<plugin>/test_status_summary.py``); this is
the page's side of it — the shortcut writer handed on, and a line that cannot be written left
out rather than taking the page down.
"""

from __future__ import annotations

import pytest

from omnia.core.language.i18n import tr
from omnia.core.plugin import FeaturePlugin
from omnia.gui.shell.settings.page import StatusLines
from omnia.plugins.reviewing.auto_flip import AutoFlipPlugin
from omnia.plugins.reviewing.voice_answer import VoiceAnswerPlugin


class _Silent(FeaturePlugin):
    id = "silent"


class _Broken(FeaturePlugin):
    id = "broken"

    def status_summary(self, values, *, describe_shortcut=str) -> str:
        raise AttributeError("no such setting")


class TestTheLines:
    def test_a_plugins_own_line_is_shown(self):
        line = StatusLines().of(AutoFlipPlugin(), {"delay_question_seconds": 5.0})

        assert tr(line) == "Question 5 s, answer 3 s · waits for audio"

    def test_the_pages_shortcut_writer_is_handed_on(self):
        lines = StatusLines(describe_shortcut=lambda keys: "⇧⌘R")

        line = lines.of(VoiceAnswerPlugin(), {"shortcut": "Ctrl+Shift+R"})

        assert tr(line) == "Record with ⇧⌘R"


class TestWhenThereIsNoLine:
    def test_a_plugin_without_one_shows_its_description(self):
        assert StatusLines().of(_Silent(), {}) == ""

    @pytest.mark.parametrize(
        "values", [{"delay_answer_seconds": "soon"}, {"delay_answer_seconds": None}]
    )
    def test_a_value_another_build_wrote_wrong_leaves_it_out(self, values):
        assert StatusLines().of(AutoFlipPlugin(), values) == ""

    def test_a_line_that_cannot_be_written_leaves_it_out(self):
        assert StatusLines().of(_Broken(), {}) == ""
