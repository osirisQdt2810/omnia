"""Voice Answer's line on the settings overview (``status_summary``)."""

from __future__ import annotations

from omnia.core.i18n import tr
from omnia.plugins.voice_answer import VoiceAnswerPlugin


class TestTheLine:
    def test_it_says_its_keys_as_this_platform_writes_them(self):
        line = VoiceAnswerPlugin().status_summary(
            {"shortcut": "Ctrl+Shift+R", "grade_from_coverage": True},
            describe_shortcut=lambda keys: "⇧⌘R",
        )

        assert tr(line) == "Record with ⇧⌘R · grades from what you said"

    def test_no_shortcut_says_so(self):
        line = VoiceAnswerPlugin().status_summary({"shortcut": ""})

        assert tr(line) == "No record shortcut"
