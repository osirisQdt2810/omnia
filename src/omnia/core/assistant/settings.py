"""The Assistant's own settings: ``[assistant]`` in ``features.toml`` (synced).

One today: ``share_setup``, the pane's "Use my setup" switch. On by default (an opt-out): what
it sends is on a strict allowlist that holds nothing personal, and the pane's "What is sent"
shows it verbatim (``prompting/setup_snapshot.py``). Raw reads, merged writes (ADR-010/027):
a key a newer build adds survives, and an unreadable value reads as the default.
"""

from __future__ import annotations

from typing import Any, ClassVar

from omnia.core.logging import get_logger

logger = get_logger("assistant")


class AssistantSettings:
    """Reads and writes ``[assistant]``.

    Args:
        repo: The config repository.
    """

    SECTION: ClassVar[str] = "assistant"
    #: Persisted key names (ADR-010: never renamed).
    SHARE_SETUP: ClassVar[str] = "share_setup"

    def __init__(self, repo: Any) -> None:
        self._repo = repo

    def share_setup(self) -> bool:
        """Whether the learner's setup is sent with a question (on unless turned off)."""
        try:
            value = self._repo.raw_section(self.SECTION).get(self.SHARE_SETUP, True)
        # Boundary: a config that cannot be read must not stop a question; it reads as on.
        except Exception:
            logger.exception("assistant: cannot read [%s]", self.SECTION)
            return True
        return value if isinstance(value, bool) else True

    def set_share_setup(self, on: bool) -> None:
        """Remember the learner's choice (one merged write)."""
        self._repo.update_section(self.SECTION, {self.SHARE_SETUP: bool(on)})
