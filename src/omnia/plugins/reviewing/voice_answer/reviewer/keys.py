"""Voice Answer's keys in the reviewer: record, the Pronunciation check, and switching how the
items on the back are answered (glue).

Each key is added to the reviewer's key list (``state_shortcuts_will_change``) unless something
already holds it: Qt does not resolve a duplicate (two bindings of one sequence make it
ambiguous and NEITHER fires), so a clash would silently kill both. A key that is not bound is
said once, with the button that still does the same thing.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import Text, tr
from omnia.core.system import anki_compat
from omnia.plugins.reviewing.voice_answer.reviewer.shortcut import ReviewerShortcut

logger = get_logger("voice_answer")

_TAKEN_BY = Text(
    "Voice Answer: {key} is already used by {holders}, so it was not bound. Pick another "
    "key in Voice Answer's settings; the {button} button still works.",
    "Voice Answer: {key} đã được dùng cho {holders}, nên không được gán. Hãy chọn phím khác "
    "trong cài đặt của Voice Answer; nút {button} vẫn dùng được.",
)
_TAKEN_BY_ANKI = Text(
    "Voice Answer: {key} is already used by one of Anki's reviewer keys, so it was not "
    "bound. Pick another key in Voice Answer's settings; the {button} button still works.",
    "Voice Answer: {key} trùng với một phím của màn hình ôn trong Anki, nên không được "
    "gán. Hãy chọn phím khác trong cài đặt của Voice Answer; nút {button} vẫn dùng được.",
)


@dataclass(frozen=True)
class ReviewerKey:
    """One of Voice Answer's keys.

    Attributes:
        sequence: The key, as the settings store it (``""``: none).
        action: What it does.
        button: The button that does the same, named when the key cannot be bound.
    """

    sequence: str
    action: Callable[[], None]
    button: str


class ReviewerKeys:
    """Adds Voice Answer's keys to the reviewer's, each unless something already holds it."""

    def __init__(self) -> None:
        # The keys already said to be taken: each is said once per enable.
        self._warned: set[str] = set()

    def bind(self, keys: list[ReviewerKey], shortcuts: list[Any]) -> None:
        """Append each of ``keys`` that is free to ``shortcuts`` (Anki's reviewer list)."""
        for key in keys:
            shortcut = ReviewerShortcut(key.sequence)
            if not shortcut.sequence:
                continue
            taken = anki_compat.shortcut_already_taken(shortcut.sequence)
            if shortcut.clashes_with(shortcuts) or taken:
                self._warn(shortcut.sequence, taken, key.button)
                continue
            shortcuts.append((shortcut.sequence, key.action))

    def _warn(self, sequence: str, holders: list[str], button: str) -> None:
        """Say once why a key does nothing (a doubly bound key fires neither)."""
        if sequence in self._warned:
            return
        self._warned.add(sequence)
        if holders:
            message = _TAKEN_BY.format(
                key=sequence, holders=", ".join(holders), button=button
            )
        else:
            message = _TAKEN_BY_ANKI.format(key=sequence, button=button)
        logger.warning(message)  # a Text logs its English
        anki_compat.show_tooltip(tr(message), 8000)
