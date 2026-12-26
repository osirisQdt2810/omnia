"""Idea by Idea's settings: on or off for each note type, and nothing else.

How long an idea waits, whether it is heard, what a wrong answer does and how it is graded are
Auto Flip's, Voice Answer's and Answer Grading's settings for the card, so nothing is set twice.
"""

from __future__ import annotations

from typing import Any

from pydantic import Field

from omnia.core.components.config.base import PersistedModel
from omnia.core.language.i18n import Help, Text


class LessonWalkNoteType(PersistedModel):
    """One entry of ``[lesson_walk] note_types``: the feature on ONE note type."""

    enabled: bool = Field(
        False,
        title=Text("Work idea by idea", "Chạy theo từng ý"),
        description=Help(
            what=Text(
                "On this note type's lesson cards, Auto Flip, Voice Answer and Answer Grading "
                "work on each idea in turn.",
                "Trên thẻ bài học của note type này, Auto Flip, Voice Answer và Answer Grading "
                "chạy lần lượt cho từng ý.",
            ),
            why=Text(
                "One card asks a whole lesson, and still times, hears and grades every answer.",
                "Một thẻ hỏi cả bài, mà vẫn tính giờ, nghe và chấm từng câu trả lời.",
            ),
            example=Text(
                "Five gaps: you miss the third one. The card is graded Again, the grade of "
                "its lowest idea.",
                "Năm chỗ trống: bạn sai chỗ thứ ba. Thẻ được chấm Again, điểm của ý thấp "
                "nhất.",
            ),
            watch_out=Text(
                "Off: the card still works by hand, and the button you press grades it.",
                "Tắt: thẻ vẫn dùng được bằng tay, và nút bạn nhấn chấm điểm thẻ.",
            ),
        ),
    )


class LessonWalkSettings(PersistedModel):
    """Idea by Idea's section: its note types, each with its own toggle."""

    # ``Any`` values (ADR-010): an entry that is not a table must not fail the whole section.
    note_types: dict[str, Any] = Field(
        default_factory=dict,
        renders_as="note_type_map",
        entry_model=LessonWalkNoteType,
        title=Text("Note types it works on", "Các note type được áp dụng"),
        description=Help(
            what=Text(
                "Per note type: whether its lesson cards are worked through idea by idea.",
                "Theo từng note type: thẻ bài học của nó có chạy theo từng ý không.",
            ),
            why=Text(
                "Each note type keeps its own switch.",
                "Mỗi note type giữ công tắc riêng của nó.",
            ),
        ),
    )
