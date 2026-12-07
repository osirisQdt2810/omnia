"""The 💬 button of one card, and the fixed words of its panel: :class:`ThreadButton`.

The fixed words (:data:`LABELS`) ride with the button, so the panel can say "Loading…" before
anything else arrives. The rest of what the panel shows comes with the conversation: a turn's
title (``Conversation``) and why a conversation could not be loaded (``ThreadReviewer``). Every
word is resolved in Python (``tr``): the reviewer script only places what it is given.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from omnia.core.language.i18n import Text, tr
from omnia.core.reviewer.placement.card_slot import CARD_SLOT, CardSlot
from omnia.core.reviewer.side import normalize_side

#: The button's place unless the learner moves it: the slot its card template keeps for it, and
#: the top left corner on a card without one (ADR-038).
DEFAULT_POSITION = CARD_SLOT

#: The words the button and the panel show, resolved into Omnia's language when a card is drawn.
LABELS = {
    "open": Text("Show the conversation", "Xem cuộc hội thoại"),
    "title": Text("Conversation", "Cuộc hội thoại"),
    "close": Text("Close", "Đóng"),
    "loading": Text("Loading…", "Đang tải…"),
    "error": Text("Could not load the conversation.", "Không tải được cuộc hội thoại."),
    "empty": Text(
        "Nothing to show yet: no note in this thread has both a step and a part tag.",
        "Chưa có gì để hiện: chưa note nào trong cuộc hội thoại này có cả tag lượt "
        "lẫn tag phần.",
    ),
    "interviewer": Text("Interviewer:", "Người phỏng vấn:"),
    "you": Text("You:", "Bạn:"),
    "show_rest": Text("Show the rest", "Xem phần còn lại"),
    "hide_rest": Text("Hide the rest", "Ẩn phần còn lại"),
}


@dataclass(frozen=True)
class ThreadButton:
    """The button drawn on ``note_id``'s card, on ``side``, at ``position`` (slot or corner)."""

    note_id: int
    side: str
    position: Any = DEFAULT_POSITION

    def payload(self) -> dict[str, Any]:
        """What the reviewer script needs to draw the button, as JSON-ready values.

        ``slot`` says whether to look for the card's slot, ``corner`` where the button goes
        otherwise (:meth:`CardSlot.placement`). An unknown side reads as the question side (it
        hides more) and an unknown place as the slot (ADR-024). The labels ride along, so the
        panel can say "Loading…" before the conversation arrives.
        """
        return {
            "note_id": int(self.note_id),
            "side": normalize_side(self.side),
            **CardSlot.placement(self.position),
            "labels": {key: tr(label) for key, label in LABELS.items()},
        }
