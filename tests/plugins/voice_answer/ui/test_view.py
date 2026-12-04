"""The reviewer snippets: every placeholder filled, every value passed as JSON (pure)."""

from __future__ import annotations

import json

from omnia.core.reviewer.bottom_bar import BarButton, BottomBar, ButtonLook
from omnia.core.reviewer.corner import corner_css
from omnia.core.reviewer.web_injector import WebInjector
from omnia.plugins.voice_answer.ui.view import (
    CSS,
    LABELS,
    BarRecordButton,
    ButtonState,
    CardRecordButton,
    VoiceView,
)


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
        assert VoiceView.button_js(False).rstrip().endswith('})(false, "bottom_left");')

    def test_the_button_goes_in_the_corner_it_is_given(self):
        assert (
            VoiceView.button_js(True, "top_right")
            .rstrip()
            .endswith('})(true, "top_right");')
        )

    def test_the_render_publishes_the_template_contract(self):
        js = VoiceView.render_js({})
        assert "window.omniaVoice = payload" in js
        assert 'new CustomEvent("omnia:voice"' in js
        assert "cancelable: true" in js

    def test_a_corner_is_placed_by_the_shared_corner_rules(self):
        assert CSS.startswith(corner_css("#omnia-voice-btn", "omnia-voice-at--"))
        # voice.css restates no offset of its own.
        assert "left: 12px" not in CSS and "bottom: 12px" not in CSS

    def test_every_pending_tier_has_a_label(self):
        assert {"pending_meaning", "pending_feedback"} <= set(LABELS)


class TestRecordButton:
    def test_in_a_corner_it_is_the_card_webviews_button(self):
        evals: list[str] = []
        button = CardRecordButton(evals.append, show=True, corner="top_left")
        drawn = button.draw(ButtonState("idle", "", "Answer by voice"))
        assert drawn.startswith(VoiceView.button_js(True, "top_left"))
        assert '"phase": "idle"' in drawn
        assert button.draw() == VoiceView.button_js(True, "top_left")

        button.push(ButtonState("recording", "Recording…"))
        assert evals == [VoiceView.state_js("recording", "Recording…", "")]

    def test_in_the_bar_it_is_the_bars_button_and_nothing_in_the_card(self):
        bar = BottomBar(WebInjector())
        bar.add_button("voice_answer", BarButton(order=10, click_op="toggle"))
        button = BarRecordButton(bar, "voice_answer")

        assert button.draw() == ""
        assert bar.specs() == []  # no state yet: nothing drawn
        assert button.draw(ButtonState("idle", "", "Answer by voice")) == ""
        button.push(ButtonState("transcribing", "Transcribing…", ""))

        [spec] = bar.specs()
        assert spec == BarButton(order=10, click_op="toggle").spec(
            "voice_answer", ButtonLook("🎤", "Transcribing…", "", "transcribing")
        )
