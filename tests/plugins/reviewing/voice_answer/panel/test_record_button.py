"""The 🎤 button in a corner of the card and in Anki's bottom bar (pure)."""

from __future__ import annotations

from omnia.core.reviewer.bottom_bar import BarButton, BottomBar, ButtonLook
from omnia.core.reviewer.web_injector import WebInjector
from omnia.plugins.reviewing.voice_answer.panel.record_button import (
    BarRecordButton,
    ButtonState,
    CardRecordButton,
)
from omnia.plugins.reviewing.voice_answer.panel.view import VoiceView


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
