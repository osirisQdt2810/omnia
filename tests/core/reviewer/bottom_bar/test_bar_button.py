"""``core/reviewer/bottom_bar/bar_button``: what a plugin declares and how its button looks."""

from __future__ import annotations

import pytest

from omnia.core.reviewer.bottom_bar import BarButton, ButtonLook
from omnia.core.reviewer.bottom_bar.bar_button import button_id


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
            "enabled": True,
        }

    def test_a_panel_button_sends_nothing_of_its_own(self):
        spec = BarButton(order=20, panel=True).spec("grading_status", ButtonLook("⚖"))
        assert (spec["click"], spec["panel"]) == ("", True)

    def test_the_accessible_name_falls_back_to_the_label_then_the_icon(self):
        button = BarButton(order=1)
        assert button.spec("p", ButtonLook("⚖", "→ Good"))["name"] == "→ Good"
        assert button.spec("p", ButtonLook("⚖"))["name"] == "⚖"

    def test_a_plugins_further_button_routes_its_click_to_the_plugin(self):
        spec = BarButton(order=15, click_op="pron_toggle").spec(
            button_id("voice_answer", "pron"), ButtonLook("🗣", enabled=False)
        )
        assert spec["plugin"] == "voice_answer.pron"
        assert spec["click"] == "omnia:voice_answer:pron_toggle"
        assert spec["enabled"] is False


class TestButtonId:
    def test_the_first_button_is_the_plugin_and_a_further_one_is_named(self):
        assert button_id("voice_answer") == "voice_answer"
        assert button_id("voice_answer", "pron") == "voice_answer.pron"

    def test_a_name_is_one_lower_case_word(self):
        for bad in ("Pron", "two words", "a.b", "-x"):
            with pytest.raises(ValueError):
                button_id("voice_answer", bad)
