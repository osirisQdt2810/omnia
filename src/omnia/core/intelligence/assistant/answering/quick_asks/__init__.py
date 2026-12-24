"""Quick asks: the questions a learner keeps to ask about the card on screen with one press.

* :mod:`.question`: :class:`QuickAsk`, one saved question: its words, where it is offered
  (:class:`AskScope`), what keeps it from being asked on a card, and its words with the card's
  fields in them;
* :mod:`.book`: :class:`QuickAskBook`, the learner's list in ``[assistant]`` (synced), and the
  asks a sample ships, each added once.

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

from omnia.core.intelligence.assistant.answering.quick_asks.book import QuickAskBook
from omnia.core.intelligence.assistant.answering.quick_asks.question import (
    SELECTION,
    AskScope,
    QuickAsk,
)

__all__ = ["SELECTION", "AskScope", "QuickAsk", "QuickAskBook"]
