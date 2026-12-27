"""A card with a dark look of its own is shown as it was drawn (:class:`OwnDarkLook`).

When the theme changes while Anki runs (by hand, or as the system turns dark in the evening), Anki
switches Chromium's forced dark mode on for its webviews; started dark, it does not. The forced mode
recolours what is dark on bright and turns grey photos into negatives, whatever ``color-scheme`` the
page declares (measured on Qt 6.8). A card without a dark look gains by it, and so does one that has
it in parts (AnkiVocabulary). A card drawn for the dark as a whole says so with ``color-scheme: dark``
in its styling: the mode is off while such a card is on screen, and as Anki has it for every other,
and for the deck list, which Anki draws in the same webview once the review ends.
"""

from __future__ import annotations

import re
from typing import Any, ClassVar, Optional

from omnia.core.system import anki_compat

_OWN = re.compile(r"\bcolor-scheme\s*:[^;}]*\bdark\b", re.IGNORECASE)
_HOOKS = ("reviewer_did_show_question", "reviewer_did_show_answer")


class OwnDarkLook:
    """Turns the reviewer's forced dark mode off for cards that need none."""

    #: The one at work while the library runs.
    _running: ClassVar[Optional[OwnDarkLook]] = None

    def __init__(self) -> None:
        self._installed = False
        #: Whether this turned it off, so that only then it is turned on again.
        self._off = False

    @classmethod
    def start(cls) -> None:
        """Keep the cards' own look from now on, once."""
        cls.stop()
        cls._running = cls()
        cls._running.install()

    @classmethod
    def stop(cls) -> None:
        """No more; harmless when it never started."""
        if cls._running is not None:
            cls._running.uninstall()
        cls._running = None

    def install(self) -> None:
        """Follow the cards shown, and the theme. Idempotent."""
        if self._installed:
            return
        for hook in _HOOKS:
            anki_compat.subscribe_hook(hook, self._on_card)
        anki_compat.subscribe_hook("reviewer_will_end", self._give_back)
        # Anki's own webviews subscribed as they were made, so they have switched it by now.
        anki_compat.subscribe_hook("theme_did_change", self._on_theme)
        self._installed = True

    def uninstall(self) -> None:
        """Leave the webview as Anki has it (safe when not installed)."""
        if not self._installed:
            return
        for hook in _HOOKS:
            anki_compat.unsubscribe_hook(hook, self._on_card)
        anki_compat.unsubscribe_hook("reviewer_will_end", self._give_back)
        anki_compat.unsubscribe_hook("theme_did_change", self._on_theme)
        self._installed = False
        self._give_back()

    @staticmethod
    def has_own(css: str) -> bool:
        """Whether a note type's styling says that its cards are drawn for the dark."""
        return bool(_OWN.search(css or ""))

    def _on_card(self, card: Any) -> None:
        if self.has_own(anki_compat.card_styling(card)):
            self._off = anki_compat.set_forced_dark(False) or self._off
        else:
            self._give_back()

    def _on_theme(self) -> None:
        self._off = False  # Anki has just set it afresh
        card = anki_compat.current_card()
        if card is not None:
            self._on_card(card)

    def _give_back(self) -> None:
        if self._off:
            anki_compat.set_forced_dark(True)
            self._off = False
