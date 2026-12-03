"""The reviewer snippets: every placeholder filled, every value passed as JSON (pure)."""

from __future__ import annotations

import json

from omnia.plugins.voice_answer.view import CSS, LABELS, VoiceView


class TestVoiceView:
    def test_every_snippet_has_its_placeholders_filled(self):
        snippets = [
            VoiceView.button_js(True),
            VoiceView.state_js("recording", "Recording…", "stop"),
            VoiceView.fill_js("x", True),
            VoiceView.render_js({"transcript": "x"}),
            VoiceView.remove_js(),
        ]
        for js in snippets:
            assert "__" not in js.replace("__proto__", "")
            assert js.startswith("(function")

    def test_a_transcript_reaches_the_page_as_json_not_markup(self):
        said = 'He said "<b>hi</b>" \\ then left'
        fill = VoiceView.fill_js(said, False)
        assert json.dumps(said) in fill
        render = VoiceView.render_js({"transcript": said})
        assert json.dumps({"transcript": said, "labels": LABELS}) in render
        assert "innerHTML" not in render

    def test_the_button_can_be_hidden(self):
        assert VoiceView.button_js(False).rstrip().endswith("})(false);")

    def test_the_render_publishes_the_template_contract(self):
        js = VoiceView.render_js({})
        assert "window.omniaVoice = payload" in js
        assert 'new CustomEvent("omnia:voice"' in js
        assert "cancelable: true" in js

    def test_css_keeps_clear_of_auto_flips_corner(self):
        assert "#omnia-voice-btn" in CSS and "left: 12px" in CSS

    def test_every_pending_tier_has_a_label(self):
        assert {"pending_meaning", "pending_feedback"} <= set(LABELS)
