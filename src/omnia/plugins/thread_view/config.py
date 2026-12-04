"""Conversation View settings model (the plugin's own Pydantic v1 config).

The generic settings form is derived from it via
:func:`omnia.core.config.schema.schema_from_model`.
"""

from __future__ import annotations

from pydantic import Field

from omnia.core.config.base import PersistedModel
from omnia.core.i18n import Text
from omnia.core.reviewer.corner import CORNER_LABELS, CORNERS
from omnia.plugins.thread_view.domain import (
    DEFAULT_ANSWER_FIELD,
    DEFAULT_FALLBACK_FIELD,
    DEFAULT_PART_PREFIX,
    DEFAULT_POSITION,
    DEFAULT_QUESTION_FIELD,
    DEFAULT_STEP_PREFIX,
    DEFAULT_THREAD_PREFIX,
)


class ThreadViewSettings(PersistedModel):
    """Settings for the reviewer's conversation button and panel.

    The prefixes and field names are plain strings: a blank one reads as its default
    (``domain.ThreadSpec.from_settings``), never as "match everything".
    """

    thread_prefix: str = Field(
        DEFAULT_THREAD_PREFIX,
        title=Text("Thread tag prefix", "Tiền tố tag cuộc hội thoại"),
        description=Text(
            "The start of the tag naming the thread a note belongs to.\n"
            "• thread:: (default): a note tagged thread::amazon-01 is in the thread "
            "amazon-01.\n"
            "• The button shows only on cards whose note has such a tag.",
            "Phần đầu của tag cho biết note thuộc cuộc hội thoại nào.\n"
            "• thread:: (mặc định): note có tag thread::amazon-01 thuộc cuộc hội thoại "
            "amazon-01.\n"
            "• Nút chỉ hiện trên thẻ có note mang tag như vậy.",
        ),
    )
    step_prefix: str = Field(
        DEFAULT_STEP_PREFIX,
        title=Text("Turn tag prefix", "Tiền tố tag lượt"),
        description=Text(
            "The start of the tag giving a note's turn: the interviewer's question number.\n"
            "• thread-step:: (default): thread-step::3 and thread-step::03 are both turn 3.",
            "Phần đầu của tag cho biết lượt của note: số thứ tự câu hỏi của người phỏng "
            "vấn.\n"
            "• thread-step:: (mặc định): thread-step::3 và thread-step::03 đều là lượt 3.",
        ),
    )
    part_prefix: str = Field(
        DEFAULT_PART_PREFIX,
        title=Text("Part tag prefix", "Tiền tố tag phần"),
        description=Text(
            "The start of the tag giving which part of a long answer a note holds.\n"
            "• thread-part:: (default): thread-part::2 is the second part.\n"
            "• Only notes with a part tag are listed in the conversation; the other notes "
            "of the thread still show the button.",
            "Phần đầu của tag cho biết note giữ phần nào của một câu trả lời dài.\n"
            "• thread-part:: (mặc định): thread-part::2 là phần thứ hai.\n"
            "• Chỉ note có tag phần mới được liệt kê trong cuộc hội thoại; các note khác "
            "của cuộc hội thoại vẫn hiện nút.",
        ),
    )
    question_field: str = Field(
        DEFAULT_QUESTION_FIELD,
        title=Text("Question field", "Field câu hỏi"),
        description=Text(
            "The field holding the interviewer's question (default: Prompt).",
            "Field chứa câu hỏi của người phỏng vấn (mặc định: Prompt).",
        ),
    )
    answer_field: str = Field(
        DEFAULT_ANSWER_FIELD,
        title=Text("Answer field", "Field câu trả lời"),
        description=Text(
            "The field holding your part of the answer (default: Answer).",
            "Field chứa phần câu trả lời của bạn (mặc định: Answer).",
        ),
    )
    fallback_field: str = Field(
        DEFAULT_FALLBACK_FIELD,
        title=Text("Fallback answer field", "Field câu trả lời dự phòng"),
        description=Text(
            "Read when the answer field is empty or missing (default: Back).",
            "Được đọc khi field câu trả lời trống hoặc không có (mặc định: Back).",
        ),
    )
    # A plain ``str`` with ``choices`` rather than a ``Literal`` (ADR-010): a corner added by a
    # newer build must not make this one refuse the section (``normalize_corner``).
    position: str = Field(
        DEFAULT_POSITION,
        title=Text("Position", "Vị trí"),
        choices=CORNERS,
        choice_labels=CORNER_LABELS,
        description=Text(
            "Which corner of the card area the 💬 button sits in.\n"
            "• Top left (default): Grading Status' label starts top right.\n"
            "• It floats over the card without moving it, and never covers Anki's "
            "answer buttons; the top corners sit below Anki's flag and mark star.",
            "Nút 💬 nằm ở góc nào của vùng thẻ.\n"
            "• Trên bên trái (mặc định): nhãn của Grading Status mặc định ở trên bên "
            "phải.\n"
            "• Nút nổi trên thẻ mà không đẩy thẻ đi, và không bao giờ che các nút trả lời "
            "của Anki; hai góc trên nằm dưới cờ và ngôi sao đánh dấu của Anki.",
        ),
    )
    show_later_turns: bool = Field(
        False,
        title=Text("Show what comes after this card", "Hiện những gì sau thẻ này"),
        description=Text(
            "Open the panel with what comes after this card already shown: the later "
            "parts of its turn and the later turns.\n"
            "• Off (default): they wait behind Show the rest.\n"
            "• Never this card's own answer: on the question side it stays behind Show "
            "the rest.",
            "Mở bảng với những gì sau thẻ này đã hiện sẵn: các phần sau trong lượt của "
            "thẻ và các lượt sau.\n"
            "• Tắt (mặc định): chúng nằm sau nút Xem phần còn lại.\n"
            "• Không bao giờ hiện câu trả lời của chính thẻ này: ở mặt câu hỏi, nó vẫn "
            "nằm sau nút Xem phần còn lại.",
        ),
    )
