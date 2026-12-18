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
    "mock_title": Text("Mock interview", "Phỏng vấn thử"),
    "close": Text("Close", "Đóng"),
    "loading": Text("Loading…", "Đang tải…"),
    "error": Text("Could not load the conversation.", "Không tải được cuộc hội thoại."),
    "empty": Text(
        "Nothing to show yet: no note of this conversation has a step tag.",
        "Chưa có gì để hiện: chưa note nào của cuộc hội thoại này có tag lượt.",
    ),
    "interviewer": Text("Interviewer:", "Người phỏng vấn:"),
    "you": Text("You:", "Bạn:"),
    "no_answer": Text("No model answer yet.", "Chưa có câu trả lời mẫu."),
    "show_rest": Text("Show the rest", "Xem phần còn lại"),
    "hide_rest": Text("Hide the rest", "Ẩn phần còn lại"),
    "recall": Text("R {percent} %", "R {percent} %"),
    "locked": Text("Locked", "Đang khóa"),
    "learn_deck": Text("Open the Learn deck", "Mở deck Learn"),
    "topic_tip": Text(
        "See this topic in Interview Prep's Topics view",
        "Xem chủ đề này trong mục Chủ đề của Interview Prep",
    ),
    "scenario": Text("Scenario", "Tình huống"),
    "rubric": Text(
        "Rubric: tick what you covered", "Rubric: đánh dấu những gì bạn đã nói"
    ),
    "rubric_score": Text("{ticked} of {total}", "{ticked}/{total}"),
    "pushbacks": Text("Pushbacks", "Câu vặn lại"),
    "practise": Text("▶ Practise the whole conversation", "▶ Luyện cả cuộc hội thoại"),
    "practise_tip": Text(
        "The interviewer asks each step in turn; answer aloud. Nothing is graded.",
        "Người phỏng vấn lần lượt hỏi từng lượt; bạn trả lời thành tiếng. Không chấm điểm.",
    ),
    "stop": Text("Stop", "Dừng"),
    "done_speaking": Text("I'm done", "Tôi nói xong"),
    "listening": Text(
        "Listening… answer aloud.", "Đang nghe… hãy trả lời thành tiếng."
    ),
    "recording": Text("Recording…", "Đang ghi âm…"),
    "transcribing": Text("Transcribing…", "Đang chép lời…"),
    "self_check": Text(
        "Voice Answer is off: answer aloud, then tick the key phrases you said.",
        "Voice Answer đang tắt: hãy trả lời thành tiếng, rồi đánh dấu các cụm từ khóa bạn "
        "đã nói.",
    ),
    "reveal": Text("Show the model answer", "Xem câu trả lời mẫu"),
    "next": Text("Next question", "Câu tiếp theo"),
    "heard": Text("You said:", "Bạn đã nói:"),
    "missed": Text("Missed:", "Bỏ sót:"),
    "summary": Text("How it went", "Kết quả"),
    "summary_none": Text(
        "Every key phrase said, and no slow start.",
        "Đã nói đủ mọi cụm từ khóa, và không bắt đầu chậm lần nào.",
    ),
    "again": Text("Practise again", "Luyện lại"),
    "back": Text("Back to the conversation", "Quay lại cuộc hội thoại"),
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
