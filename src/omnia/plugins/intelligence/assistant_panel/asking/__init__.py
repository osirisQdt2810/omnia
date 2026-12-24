"""Asking the Assistant about the card on screen.

* :mod:`.session`: :class:`PanelAssistant`, the Assistant's session, drawing and microphone;
* :mod:`.card_reader`: :class:`CardReader`, the card as a question sends it;
* :mod:`.conversation`: :class:`CardConversation`, one card's conversation behind the panel;
* :mod:`.remembered`: :class:`RememberedAnswers`, answers kept on this computer, so a card that
  comes back days later is not asked about twice.
"""

from __future__ import annotations

from omnia.plugins.intelligence.assistant_panel.asking.card_reader import CardReader
from omnia.plugins.intelligence.assistant_panel.asking.conversation import (
    CardConversation,
)
from omnia.plugins.intelligence.assistant_panel.asking.remembered import (
    RememberedAnswers,
)
from omnia.plugins.intelligence.assistant_panel.asking.session import PanelAssistant

__all__ = [
    "CardConversation",
    "CardReader",
    "PanelAssistant",
    "RememberedAnswers",
]
