"""Typed Answers' settings: the key that submits (:class:`AnswerKeySettings`)."""

from __future__ import annotations

from pydantic import Field

from omnia.core.components.config.base import PersistedModel
from omnia.core.language.i18n import Help, Text

#: The keys on offer, Anki's own first. The page script knows the same three names.
ENTER = "enter"
TAB = "tab"
CTRL_ENTER = "ctrl_enter"
KEYS = (ENTER, TAB, CTRL_ENTER)


class AnswerKeySettings(PersistedModel):
    """The key that submits a typed answer, on every card."""

    # A plain ``str`` with ``choices`` (ADR-010): a key a later build offers reads as Enter here.
    submit_key: str = Field(
        ENTER,
        title=Text("Key that submits what you type", "Phím nộp câu trả lời bạn gõ"),
        choices=KEYS,
        choice_labels={
            ENTER: Text("Enter", "Enter"),
            TAB: Text("Tab", "Tab"),
            CTRL_ENTER: Text("Ctrl / ⌘ + Enter", "Ctrl / ⌘ + Enter"),
        },
        description=Help(
            what=Text(
                "The key you press when you have finished typing an answer on a card.",
                "Phím bạn nhấn khi đã gõ xong câu trả lời trên thẻ.",
            ),
            why=Text(
                "Pick one that is easier to reach, or harder to press by accident.",
                "Chọn phím dễ với hơn, hoặc khó bấm nhầm hơn.",
            ),
            details=(
                Text(
                    "It works in every box you answer in: the card's own typing box, the one "
                    "in Memory Stages' hint, and Voice Answer's typing bar on the back.",
                    "Dùng được ở mọi ô để trả lời: ô gõ của thẻ, ô trong gợi ý của Memory "
                    "Stages, và thanh gõ của Voice Answer ở mặt sau.",
                ),
                Text(
                    "With another key than Enter, Enter does nothing in those boxes.",
                    "Khi chọn phím khác Enter, Enter không làm gì trong các ô đó.",
                ),
            ),
            watch_out=Text(
                "Outside a box nothing changes: Enter and Space still show the answer and "
                "grade the card.",
                "Ngoài ô gõ thì không có gì thay đổi: Enter và Space vẫn hiện đáp án và chấm "
                "thẻ.",
            ),
        ),
    )
