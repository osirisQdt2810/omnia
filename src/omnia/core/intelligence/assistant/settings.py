"""The Assistant's own settings: ``[assistant]`` in ``features.toml`` (synced).

* ``share_setup`` — the pane's "Use my collection" switch (its key keeps the name it had as
  "Use my setup", ADR-010). On by default (an opt-out): with it on, a question goes out with the
  switched-on features and their simple settings (``answering/prompting/setup_snapshot.py``) and the
  facts of the learner's collection it needs — deck and note type names, counts, deck options,
  the features acting on them (``core/intelligence/assistant/collection``). Off: nothing about the setup or
  the collection is sent.
* ``include_cards`` — "Let the Assistant read my cards" (ADR-070; the key keeps the name it had
  as "Include card contents", ADR-010). On by default: the agent may search the learner's notes
  and read one in full with its cards' schedules, and the one-call answer may be shown the notes
  a question is about. Off: no note-content tool is offered and no note is indexed. A learner
  who turned the old switch off keeps it off: only an unset key reads as on.

* ``live_transcription`` — "Live transcription" (ADR-120). On by default: with a speech model that
  transcribes live (omnia-infer's ``stream`` capability) the microphone shows the question's
  words while it is spoken, and a final pass corrects them. Off: the question is transcribed
  once it is finished, as before.

* ``card_button``, ``card_shortcut``, ``panel_width``: the panel that asks about the card being
  reviewed (ADR-146): whether its 💬 is in Anki's bottom bar, the key that opens and closes it,
  and how wide it was left.
* ``quick_asks``, ``quick_asks_shipped``: the learner's saved questions
  (:class:`~.answering.quick_asks.QuickAskBook`).

Raw reads, merged writes (ADR-010/027): a key a newer build adds survives, and an unreadable
value reads as the default.
"""

from __future__ import annotations

from typing import Any, ClassVar

from omnia.core.components.logs import get_logger

logger = get_logger("assistant")


class AssistantSettings:
    """Reads and writes ``[assistant]``.

    Args:
        repo: The config repository.
    """

    SECTION: ClassVar[str] = "assistant"
    #: Persisted key names (ADR-010: never renamed).
    SHARE_SETUP: ClassVar[str] = "share_setup"
    INCLUDE_CARDS: ClassVar[str] = "include_cards"
    LIVE_TRANSCRIPTION: ClassVar[str] = "live_transcription"
    CARD_BUTTON: ClassVar[str] = "card_button"
    CARD_SHORTCUT: ClassVar[str] = "card_shortcut"
    PANEL_WIDTH: ClassVar[str] = "panel_width"
    #: Free in Anki's reviewer and its menus.
    DEFAULT_SHORTCUT: ClassVar[str] = "Ctrl+Shift+E"
    DEFAULT_WIDTH: ClassVar[int] = 380

    def __init__(self, repo: Any) -> None:
        self._repo = repo

    def share_setup(self) -> bool:
        """Whether the setup and the collection facts are sent (on unless turned off)."""
        return self._flag(self.SHARE_SETUP, True)

    def set_share_setup(self, on: bool) -> None:
        """Remember the learner's choice (one merged write)."""
        self._repo.update_section(self.SECTION, {self.SHARE_SETUP: bool(on)})

    def include_cards(self) -> bool:
        """Whether the Assistant may read the learner's cards (on unless turned off)."""
        return self._flag(self.INCLUDE_CARDS, True)

    def set_include_cards(self, on: bool) -> None:
        """Remember the learner's choice (one merged write)."""
        self._repo.update_section(self.SECTION, {self.INCLUDE_CARDS: bool(on)})

    def live_transcription(self) -> bool:
        """Whether a spoken question is transcribed live where its model can (on unless turned
        off)."""
        return self._flag(self.LIVE_TRANSCRIPTION, True)

    def set_live_transcription(self, on: bool) -> None:
        """Remember the learner's choice (one merged write)."""
        self._repo.update_section(self.SECTION, {self.LIVE_TRANSCRIPTION: bool(on)})

    def card_button(self) -> bool:
        """Whether the 💬 is in Anki's bottom bar while reviewing (on unless turned off)."""
        return self._flag(self.CARD_BUTTON, True)

    def set_card_button(self, on: bool) -> None:
        """Remember the learner's choice (one merged write)."""
        self._repo.update_section(self.SECTION, {self.CARD_BUTTON: bool(on)})

    def card_shortcut(self) -> str:
        """The key that opens and closes the panel about the card (``""``: none)."""
        value = self._read(self.CARD_SHORTCUT, self.DEFAULT_SHORTCUT)
        return value if isinstance(value, str) else self.DEFAULT_SHORTCUT

    def set_card_shortcut(self, sequence: str) -> None:
        """Remember the key (one merged write)."""
        self._repo.update_section(self.SECTION, {self.CARD_SHORTCUT: str(sequence)})

    def panel_width(self) -> int:
        """How wide the panel about the card was left, in pixels."""
        value = self._read(self.PANEL_WIDTH, self.DEFAULT_WIDTH)
        whole = isinstance(value, int) and not isinstance(value, bool) and value > 0
        return value if whole else self.DEFAULT_WIDTH

    def set_panel_width(self, width: int) -> None:
        """Remember the width (one merged write)."""
        self._repo.update_section(self.SECTION, {self.PANEL_WIDTH: int(width)})

    def _flag(self, key: str, default: bool) -> bool:
        value = self._read(key, default)
        return value if isinstance(value, bool) else default

    def _read(self, key: str, default: Any) -> Any:
        try:
            return self._repo.raw_section(self.SECTION).get(key, default)
        # Boundary: a config that cannot be read must not stop a question; it reads as the
        # default.
        except Exception:
            logger.exception("assistant: cannot read [%s]", self.SECTION)
            return default
