"""Scene Quiz's settings: whether a scene asks questions, how many, and who writes them.

``[scene_quiz] note_types`` holds one entry per note type. The card reads what concerns it as
``window.omniaMovie.quiz``.
"""

from __future__ import annotations

from typing import Any

from pydantic import Field

from omnia.core.components.config.base import PersistedModel
from omnia.core.language.i18n import Help, Text

#: What the Quiz does to the suggested button.
SHOWN, SAME = "shown", "same"


class SceneQuizNoteType(PersistedModel):
    """One entry of ``[scene_quiz] note_types``: the feature on ONE note type."""

    enabled: bool = Field(
        False,
        title=Text("Ask questions about a scene", "Hỏi về một cảnh"),
        description=Help(
            what=Text(
                "The card has a mode Quiz: watch the scene, then choose the right answers.",
                "Thẻ có chế độ Quiz: xem cảnh rồi chọn câu trả lời đúng.",
            ),
            why=Text(
                "Dictation shows that you heard the words; this shows that you understood them.",
                "Dictation cho biết bạn nghe được từ; phần này cho biết bạn hiểu ý.",
            ),
            watch_out=Text(
                "Scenes you added before need their questions first: press Complete older "
                "scenes… on this page.",
                "Các cảnh đã thêm từ trước cần có câu hỏi trước: bấm Bổ sung cảnh cũ… trên "
                "trang này.",
            ),
        ),
    )
    count: str = Field(
        "3",
        requires="enabled",
        choices=("2", "3", "5"),
        choice_labels={n: Text(n, n) for n in ("2", "3", "5")},  # i18n: keep (numbers)
        title=Text("Questions for each scene", "Số câu hỏi mỗi cảnh"),
        description=Help(
            what=Text(
                "The most a scene asks, and how many are written for a new one.",
                "Nhiều nhất mỗi cảnh hỏi bao nhiêu câu, và viết bao nhiêu câu cho cảnh mới.",
            ),
            why=Text(
                "Fewer keeps a review short.",
                "Ít câu hơn thì buổi ôn ngắn hơn.",
            ),
            watch_out=Text(
                "A scene that already has its questions keeps them.",
                "Cảnh đã có câu hỏi thì giữ nguyên các câu đó.",
            ),
        ),
    )
    hint: bool = Field(
        True,
        requires="enabled",
        title=Text("Show the Hint button", "Hiện nút Hint"),
        description=Help(
            what=Text(
                "Hint plays the line that holds the answer and shows it.",
                "Hint phát câu có câu trả lời và hiện câu đó.",
            ),
            why=Text(
                "Turn it off when you want to do it by ear alone.",
                "Tắt đi khi bạn muốn làm chỉ bằng tai.",
            ),
        ),
    )
    counts: str = Field(
        SHOWN,
        requires="enabled",
        choices=(SHOWN, SAME),
        choice_labels={
            SHOWN: Text("Shown, does not count", "Chỉ hiện, không tính"),
            SAME: Text("Counts like an exercise", "Tính như một bài tập"),
        },
        title=Text("In the suggested button", "Với nút được gợi ý"),
        description=Help(
            what=Text(
                "Whether your answers here can lower the button the back suggests.",
                "Câu trả lời ở đây có làm giảm nút mà mặt sau gợi ý hay không.",
            ),
            why=Text(
                "The card trains listening; a hard question need not bring it back sooner.",
                "Thẻ này luyện nghe; một câu hỏi khó không nhất thiết phải làm thẻ quay lại sớm.",
            ),
        ),
    )
    model: str = Field(
        "",
        requires="enabled",
        renders_as="model_source",
        model_kind="text",
        provider_key="provider",
        mode_key="mode",
        offers_default=True,
        title=Text("Model that writes the questions", "Model viết câu hỏi"),
        description=Help(
            what=Text(
                "The text model that writes the questions and what Chat opens with, once for "
                "each scene.",
                "Model văn bản viết câu hỏi và câu mở đầu của Chat, một lần cho mỗi cảnh.",
            ),
            why=Text(
                "A stronger one asks what people mean, and its wrong answers are harder to "
                "rule out.",
                "Model mạnh hơn biết hỏi về ý người nói, và các câu sai của nó khó loại hơn.",
            ),
            watch_out=Text(
                "It is sent the scenes' lines.",
                "Model sẽ nhận lời thoại của các cảnh.",
            ),
        ),
    )
    #: The other two halves of :attr:`model`'s choice, saved with it.
    provider: str = Field("")
    mode: str = Field("")

    @property
    def questions(self) -> int:
        """:attr:`count` as a number."""
        return int(self.count) if self.count in ("2", "3", "5") else 3

    def on_page(self) -> dict[str, Any]:
        """What the card's page is told (a template contract)."""
        return {
            "count": self.questions,
            "hint": self.hint,
            "counts": self.counts if self.counts in (SHOWN, SAME) else SHOWN,
        }


class SceneQuizSettings(PersistedModel):
    """Scene Quiz's section: its note types, each with its own settings."""

    # ``Any`` values (ADR-010): an entry that is not a table must not fail the whole section.
    note_types: dict[str, Any] = Field(
        default_factory=dict,
        renders_as="note_type_map",
        entry_model=SceneQuizNoteType,
        title=Text("Note types it works on", "Các note type được áp dụng"),
        description=Help(
            what=Text(
                "Per note type: whether its scenes ask questions, and which model writes them.",
                "Theo từng note type: các cảnh có hỏi không, và model nào viết câu hỏi.",
            ),
            why=Text(
                "Each note type keeps its own.",
                "Mỗi note type giữ cài đặt riêng của nó.",
            ),
        ),
    )
