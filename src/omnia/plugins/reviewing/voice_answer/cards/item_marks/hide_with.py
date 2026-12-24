"""The "Hide with them" setting: the blocks of the card that hide with each item field.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from pydantic import Field

from omnia.core.language.i18n import Help, Text
from omnia.plugins.reviewing.voice_answer.cards.sections import LISTENING
from omnia.plugins.reviewing.voice_answer.listening.answer_side.fields import (
    MOVE_ON,
    ON_THE_ANSWER,
)

#: ``{item field: [block key]}``, drawn under the items' row while "Hide" is ticked.
HIDE_WITH = Field(
    default_factory=dict,
    per_note_type=True,
    scoped_only=True,
    title=Text("Hide with them", "Ẩn kèm"),
    renders_as="template_blocks",
    blocks_of="done_items",
    section=LISTENING,
    view=ON_THE_ANSWER,
    subtab=MOVE_ON,
    requires="done_hide_items",
    description=Help(
        what=Text(
            "What else on the card hides and shows together with each field.",
            "Những gì khác trên thẻ sẽ ẩn và hiện cùng mỗi field.",
        ),
        why=Text(
            "Another line can give the answer away while the field itself is hidden.",
            "Một dòng khác có thể làm lộ đáp án trong khi chính field đó đang ẩn.",
        ),
        example=Text(
            "On AnkiVocabulary, the “≈ brave” line hides with Synonyms and the “≠ cowardly” "
            "line with Antonyms.",
            "Trên AnkiVocabulary, dòng “≈ brave” ẩn cùng Synonyms và dòng “≠ cowardly” ẩn "
            "cùng Antonyms.",
        ),
        details=(
            Text(
                "Add lists the parts of the back of the card. Pick one that holds the field "
                "too, and the whole part folds into its button.",
                "Thêm liệt kê các phần ở mặt sau của thẻ. Chọn một phần chứa cả field thì cả "
                "phần đó thu lại thành nút của field.",
            ),
        ),
    ),
)
