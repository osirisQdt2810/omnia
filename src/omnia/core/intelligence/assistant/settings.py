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

    def _flag(self, key: str, default: bool) -> bool:
        try:
            value = self._repo.raw_section(self.SECTION).get(key, default)
        # Boundary: a config that cannot be read must not stop a question; it reads as the
        # default.
        except Exception:
            logger.exception("assistant: cannot read [%s]", self.SECTION)
            return default
        return value if isinstance(value, bool) else default
