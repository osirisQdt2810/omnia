"""Shortcuts' settings: the key that submits a typed answer, and Anki's letter keys
(:class:`AnswerKeySettings`)."""

from __future__ import annotations

from typing import Any

from pydantic import Field, validator

from omnia.core.components.config.base import PersistedModel
from omnia.core.language.i18n import Help, Text

#: What an earlier build stored by name, as Qt writes it (``""``: Anki's own key).
_FORMER = {"enter": "", "tab": "Tab", "ctrl_enter": "Ctrl+Return"}


class AnswerKeySettings(PersistedModel):
    """The keys of a review, on every card."""

    # Qt's portable text, ``""`` for Anki's own. An older build reads one it does not know as Enter.
    submit_key: str = Field(
        "",
        title=Text("Key that submits what you type", "Phím nộp câu trả lời bạn gõ"),
        renders_as="shortcut",
        off_label=Text("Default", "Mặc định"),
        description=Help(
            what=Text(
                "The key you press when you have finished typing an answer on a card. Default is "
                "Anki's own, Enter.",
                "Phím bạn nhấn khi đã gõ xong câu trả lời trên thẻ. Mặc định là phím của Anki, "
                "Enter.",
            ),
            why=Text(
                "Pick one that is easier to reach, or harder to press by accident.",
                "Chọn phím dễ với hơn, hoặc khó bấm nhầm hơn.",
            ),
            example=Text(
                "Press the second button, then Tab: Tab now submits what you type.",
                "Bấm nút thứ hai, rồi nhấn Tab: từ giờ Tab nộp câu bạn gõ.",
            ),
            details=(
                Text(
                    "It works in every box you answer in: the card's own typing box, the one "
                    "in Memory Stages' hint, and Voice Answer's typing bar on the back.",
                    "Dùng được ở mọi ô để trả lời: ô gõ của thẻ, ô trong gợi ý của Memory "
                    "Stages, và thanh gõ của Voice Answer ở mặt sau.",
                ),
                Text(
                    "With a key of your own, Enter does nothing in those boxes.",
                    "Khi bạn đặt phím riêng, Enter không làm gì trong các ô đó.",
                ),
            ),
            watch_out=Text(
                "Pick a key you do not write with: a letter would submit instead of being typed.",
                "Chọn phím không dùng để viết: một chữ cái sẽ nộp bài thay vì được gõ ra.",
            ),
        ),
    )
    letters_off: bool = Field(
        False,
        title=Text(
            "Turn off letter shortcuts while reviewing",
            "Tắt phím tắt chữ khi đang ôn",
        ),
        description=Help(
            what=Text(
                "While you review, a letter you type outside a box no longer opens a window or "
                "changes the card.",
                "Khi đang ôn, chữ bạn gõ ngoài ô không còn mở cửa sổ hay làm gì với thẻ nữa.",
            ),
            why=Text(
                "You may start typing before the box shows: “a” would open Add, “b” the browser.",
                "Bạn có thể gõ trước khi ô kịp hiện: “a” sẽ mở Thêm, “b” mở trình duyệt thẻ.",
            ),
            details=(
                Text(
                    "Off: every letter Anki uses, and signs such as - = ! @ *, which bury, suspend or "
                    "mark the card.",
                    "Bị tắt: mọi chữ cái Anki dùng, và các dấu như - = ! @ *, vốn để hoãn, tạm ngưng "
                    "hoặc đánh dấu thẻ.",
                ),
                Text(
                    "Still on: Space, Enter, the digits, the keys that grade, F5 to replay the audio, "
                    "and every key with Ctrl, Alt or ⌘.",
                    "Vẫn dùng được: Space, Enter, các phím số, các phím chấm điểm, F5 để phát lại audio, "
                    "và mọi phím đi cùng Ctrl, Alt hoặc ⌘.",
                ),
                Text(
                    "A letter that only another add-on uses still works, so typing it outside a box "
                    "sets it off.",
                    "Chữ cái chỉ add-on khác dùng vẫn hoạt động, nên gõ nó ngoài ô thì add-on đó sẽ "
                    "chạy.",
                ),
                Text(
                    "Outside a review, Anki's letters work as ever.",
                    "Ngoài lúc ôn, các phím chữ của Anki vẫn như cũ.",
                ),
            ),
            watch_out=Text(
                "R (replay), E (edit) and U (undo) go too: use F5, the Edit button and Ctrl / ⌘ + Z.",
                "R (phát lại), E (sửa) và U (hoàn tác) cũng tắt: dùng F5, nút Edit và Ctrl / ⌘ + Z.",
            ),
        ),
    )

    # pydantic v1's validator is untyped, so mypy calls the decorated method untyped.
    @validator("submit_key", pre=True)  # type: ignore[misc]
    @classmethod
    def _read_former(cls, value: Any) -> str:
        """A key stored by name, as Qt writes it."""
        text = str(value or "")
        return _FORMER.get(text, text)
