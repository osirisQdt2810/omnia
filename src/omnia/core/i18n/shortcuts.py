"""A key combination, written the way this computer's keyboard labels it (:class:`ShortcutLabel`).

Shortcuts are stored and bound as Qt's portable text (``"Ctrl+Shift+R"``, ADR-042), and on macOS
Qt binds ``Ctrl`` to the ⌘ key and ``Meta`` to Control. A label that shows the portable text
there tells a Mac user to press Control, which does nothing. So every label that names a key
combination goes through :class:`ShortcutLabel`: macOS reads ``⇧⌘R`` (the glyphs and order of
its own menus, as Qt's native text writes them), every other platform the portable text as it is.

Pure: no Qt, no ``aqt``/``anki`` — the platform is ``sys.platform`` unless a test names another.
"""

from __future__ import annotations

import re
import sys
from typing import Optional

#: macOS's glyph for each Qt modifier, in the order its menus write them (⌃⌥⇧⌘).
_MAC_MODIFIERS: tuple[tuple[str, str], ...] = (
    ("Meta", "⌃"),  # i18n: keep (a key glyph)
    ("Alt", "⌥"),  # i18n: keep (a key glyph)
    ("Shift", "⇧"),  # i18n: keep (a key glyph)
    ("Ctrl", "⌘"),  # i18n: keep (a key glyph)
)
_MODIFIER_NAMES = frozenset(name for name, _glyph in _MAC_MODIFIERS)

#: A shortcut written inside a sentence: one or more modifiers, then a key — a letter or digit,
#: a function key, a named key, or one punctuation key (``Ctrl+]``).
_IN_TEXT = re.compile(
    r"(?<![\w+])"
    r"(?:(?:Ctrl|Shift|Alt|Meta)\+)+"
    r"(?:F\d{1,2}\b|Space\b|Enter\b|Return\b|Esc\b|Tab\b|Backspace\b|Del\b"
    r"|[A-Za-z0-9](?![A-Za-z0-9])|[\[\]\\/;',.=`-])"
)


def this_platform() -> str:
    """The keyboard this computer labels its keys for (``sys.platform``), read per call."""
    return sys.platform


class ShortcutLabel:
    """Writes key combinations for one platform.

    Args:
        platform: A ``sys.platform`` value; this computer's (:func:`this_platform`) when None.
    """

    def __init__(self, platform: Optional[str] = None) -> None:
        self._mac = (platform or this_platform()) == "darwin"

    def native(self, portable: str) -> str:
        """``portable`` (``"Ctrl+Shift+R"``) as this platform writes it (``⇧⌘R`` on macOS).

        Anything that is not a modifier combination (``"F9"``, ``"]"``, ``""``) is returned as
        it is, as is every combination off macOS.
        """
        if not self._mac or "+" not in portable:
            return portable
        parts = portable.split("+")
        # "Ctrl++" is Ctrl and the plus key: the split leaves two empty parts at the end.
        if portable.endswith("++"):
            parts = [*parts[:-2], "+"]
        *modifiers, key = parts
        if not modifiers or not set(modifiers) <= _MODIFIER_NAMES:
            return portable
        glyphs = "".join(glyph for name, glyph in _MAC_MODIFIERS if name in modifiers)
        return glyphs + (key.upper() if len(key) == 1 else key)

    def in_text(self, text: str) -> str:
        """``text`` with every shortcut written in it (``press Ctrl+J``) made :meth:`native`."""
        if not self._mac or "+" not in text:
            return text
        return _IN_TEXT.sub(lambda found: self.native(found.group(0)), text)


def shortcut_label(portable: str) -> str:
    """``portable`` as this computer writes it: :meth:`ShortcutLabel.native` for one label."""
    return ShortcutLabel().native(portable)
