"""The 💬 button of one card, and every word its panel shows: :class:`ThreadButton`.

All wording lives here and is resolved (``tr``) when the card is drawn: the reviewer script only
places what it is given.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from omnia.core.i18n import Text, tr
from omnia.core.reviewer.corner import normalize_corner
from omnia.plugins.thread_view.domain.conversation import QUESTION, SIDES

#: The button's corner unless the learner moves it: Grading Status' label starts top right.
DEFAULT_POSITION = "top_left"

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
    """The button drawn on ``note_id``'s card, on ``side``, in the corner ``position``."""

    note_id: int
    side: str
    position: Any = DEFAULT_POSITION

    def payload(self) -> dict[str, Any]:
        """What the reviewer script needs to draw the button, as JSON-ready values.

        An unknown side reads as the question side (it hides more) and an unknown corner as the
        default one (ADR-024). The labels ride along, so the panel can say "Loading…" before
        the conversation arrives.
        """
        return {
            "note_id": int(self.note_id),
            "side": self.side if self.side in SIDES else QUESTION,
            "position": normalize_corner(self.position, DEFAULT_POSITION),
            "labels": {key: tr(label) for key, label in LABELS.items()},
        }
