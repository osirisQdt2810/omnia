"""Key combinations written the way each platform's keyboard labels them."""

from __future__ import annotations

import pytest

from omnia.core.language.i18n import ShortcutLabel

_MAC = ShortcutLabel("darwin")
_WINDOWS = ShortcutLabel("win32")
_LINUX = ShortcutLabel("linux")


class TestNative:
    @pytest.mark.parametrize(
        ("portable", "mac"),
        [
            ("Ctrl+Shift+R", "⇧⌘R"),
            ("Ctrl+Shift+K", "⇧⌘K"),
            ("Ctrl+Z", "⌘Z"),
            ("Ctrl+J", "⌘J"),
            ("Ctrl+]", "⌘]"),
            ("Meta+Alt+Shift+Ctrl+x", "⌃⌥⇧⌘X"),
            ("Shift+Ctrl+R", "⇧⌘R"),
            ("Ctrl+F9", "⌘F9"),
            ("Ctrl++", "⌘+"),
        ],
    )
    def test_macos_writes_the_glyphs_of_its_menus(self, portable, mac):
        assert _MAC.native(portable) == mac

    @pytest.mark.parametrize("portable", ["Ctrl+Shift+R", "Ctrl+Z", "Ctrl+]"])
    def test_windows_and_linux_keep_the_portable_text(self, portable):
        assert _WINDOWS.native(portable) == portable
        assert _LINUX.native(portable) == portable

    @pytest.mark.parametrize("portable", ["", "F9", "]", "Space", "Hyper+R"])
    def test_a_key_alone_or_an_unknown_modifier_is_left_alone(self, portable):
        assert _MAC.native(portable) == portable


class TestInText:
    def test_every_shortcut_in_a_sentence_is_rewritten_on_macos(self):
        text = "Press Ctrl+J to pause; Ctrl+Z undoes the batch, Ctrl+] resets."

        assert (
            _MAC.in_text(text) == "Press ⌘J to pause; ⌘Z undoes the batch, ⌘] resets."
        )

    def test_a_vietnamese_sentence_too(self):
        assert _MAC.in_text("Nhấn Ctrl+Shift+R để dừng") == "Nhấn ⇧⌘R để dừng"

    def test_other_platforms_leave_the_sentence_alone(self):
        text = "Press Ctrl+Shift+R, speak, and press it again."

        assert _WINDOWS.in_text(text) == text

    def test_words_that_only_look_alike_are_untouched(self):
        text = "Controls+Ctrl and a+b stay; CtrlZ is not a shortcut."

        assert _MAC.in_text(text) == text
