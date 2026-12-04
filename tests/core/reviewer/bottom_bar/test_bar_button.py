"""``core/reviewer/bottom_bar/bar_button``: what a plugin declares and how its button looks."""

from __future__ import annotations

import pytest

from omnia.core.reviewer.bottom_bar import BarButton, ButtonLook


class TestButtonLook:
    def test_a_state_is_one_css_word_or_nothing(self):
        assert ButtonLook("🎤", state="recording").state == "recording"
        assert ButtonLook("🎤").state == ""
        for bad in ("Recording", "two words", "x;y", "-x"):
            with pytest.raises(ValueError):
                ButtonLook("🎤", state=bad)


class TestSpec:
    def test_a_click_button_sends_the_plugins_own_op(self):
        spec = BarButton(order=10, click_op="toggle").spec(
            "voice_answer", ButtonLook("🎤", "Recording…", "Press to stop", "recording")
        )
        assert spec == {
            "plugin": "voice_answer",
            "order": 10,
            "icon": "🎤",
            "label": "Recording…",
            "state": "recording",
            "name": "Press to stop",
            "click": "omnia:voice_answer:toggle",
            "panel": False,
        }

    def test_a_panel_button_sends_nothing_of_its_own(self):
        spec = BarButton(order=20, panel=True).spec("grading_status", ButtonLook("⚖"))
        assert (spec["click"], spec["panel"]) == ("", True)

    def test_the_accessible_name_falls_back_to_the_label_then_the_icon(self):
        button = BarButton(order=1)
        assert button.spec("p", ButtonLook("⚖", "→ Good"))["name"] == "→ Good"
        assert button.spec("p", ButtonLook("⚖"))["name"] == "⚖"
