"""The 🗣 in Anki's bottom bar: the Pronunciation check from anywhere on the card (pure)."""

from __future__ import annotations

from omnia.core.reviewer.bottom_bar import ButtonLook
from omnia.plugins.reviewing.voice_answer.panel.check_button import (
    CLICK_OP,
    NAME,
    ORDER,
    CheckBarButton,
)


class _Bar:
    def __init__(self) -> None:
        self.added: list[tuple] = []
        self.shown: list[tuple[str, ButtonLook, str]] = []

    def add_button(self, plugin_id, button, name=""):
        self.added.append((plugin_id, button, name))

    def show(self, plugin_id, look, name=""):
        self.shown.append((plugin_id, look, name))


class TestCheckBarButton:
    def test_it_is_voice_answers_second_button_after_the_microphone(self):
        bar = _Bar()
        CheckBarButton(bar, "voice_answer", "Ctrl+Shift+K").declare()
        ((plugin, button, name),) = bar.added
        assert (plugin, name, button.order, button.click_op) == (
            "voice_answer",
            NAME,
            ORDER,
            CLICK_OP,
        )
        assert 10 < ORDER < 20  # between the 🎤 and Grading Status' ⚖ (ADR-038)

    def test_available_it_names_its_shortcut(self):
        bar = _Bar()
        CheckBarButton(bar, "voice_answer", "Ctrl+Shift+K").show(True)
        _plugin, look, name = bar.shown[-1]
        assert (look.icon, look.enabled, name) == ("🗣", True, "pron")
        assert look.tip == "Pronunciation check (Ctrl+Shift+K)"

    def test_on_a_mac_it_names_the_keys_its_keyboard_shows(self, monkeypatch):
        """Qt binds ``Ctrl`` to ⌘ on macOS: a tip saying Ctrl+Shift+K sent the learner to
        the Control key, which does nothing."""
        from omnia.core.language.i18n import shortcuts

        monkeypatch.setattr(shortcuts, "this_platform", lambda: "darwin")
        bar = _Bar()
        CheckBarButton(bar, "voice_answer", "Ctrl+Shift+K").show(True)

        assert bar.shown[-1][1].tip == "Pronunciation check (⇧⌘K)"

    def test_without_a_shortcut_the_tip_names_none(self):
        bar = _Bar()
        CheckBarButton(bar, "voice_answer", "").show(True)
        assert bar.shown[-1][1].tip == "Pronunciation check"

    def test_unavailable_it_is_dimmed_and_says_how_to_make_it_available(self):
        bar = _Bar()
        CheckBarButton(bar, "voice_answer", "Ctrl+Shift+K").show(False)
        look = bar.shown[-1][1]
        assert look.enabled is False
        assert "answer the card by voice" in look.tip
