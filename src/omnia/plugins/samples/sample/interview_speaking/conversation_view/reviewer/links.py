"""Where a step's topic chip leads: :class:`TopicLinks`.

A chip opens the Interview Prep pane's Topics view on that topic (Study Path draws its map
there and knows how to show one topic: its ``open_topic``); the "Learn deck" link beside a
locked step's reason opens Browse on the deck that topic's lessons sit in. Both ask Study Path
by name (:data:`~.progress.STUDY_PATH`), so a chip does nothing once it stops.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from omnia.core.components import services
from omnia.core.components.logs import get_logger
from omnia.core.system import anki_compat
from omnia.plugins.samples.sample.interview_speaking.conversation_view.reviewer.progress import (
    STUDY_PATH,
)

logger = get_logger("thread_view")

#: The longest topic key or deck name a page may send.
_MAX_TEXT = 300


class TopicLinks:
    """The ``topic`` and ``learn`` handlers of the panel's chips."""

    def handlers(self) -> Mapping[str, Callable[[dict[str, Any], Any], Any]]:
        """The ops the panel sends, by name."""
        return {"topic": self.on_topic, "learn": self.on_learn}

    def on_topic(self, data: dict[str, Any], _context: Any) -> dict[str, Any]:
        """Open the Topics view on ``data["topic"]`` (a topic key Study Path sent)."""
        key = _text(data.get("topic"))
        open_topic = getattr(services.lookup(STUDY_PATH), "open_topic", None)
        if not key or not callable(open_topic):
            return {"ok": False}
        # The settings window is another feature's: its failure must not break the reviewer.
        try:
            open_topic(key)
        except Exception:
            logger.exception("thread_view: could not open the topic %s", key)
            return {"ok": False}
        return {"ok": True}

    @staticmethod
    def on_learn(data: dict[str, Any], _context: Any) -> dict[str, Any]:
        """Open Browse on the deck ``data["deck"]`` names (a Learn deck Study Path sent)."""
        deck = _text(data.get("deck"))
        if not deck:
            return {"ok": False}
        anki_compat.open_browser(f'"deck:{anki_compat.escape_search_term(deck)}"')
        return {"ok": True}


def _text(value: Any) -> str:
    """A string the page sent, trimmed; ``""`` for anything else or anything too long."""
    if not isinstance(value, str) or len(value) > _MAX_TEXT:
        return ""
    return value.strip()
