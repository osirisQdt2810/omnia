"""Conversation View's settings: the feature-wide ones, and one note type's entry.

``[thread_view]`` holds the tag prefixes, the button's place and the panel's default, which are
the same on every note type (a thread's tags span them), and a ``note_types`` map whose entries
say, per note type, whether the button shows and which fields hold the question and the answer
(ADR-040). The Sample Library draws both: the entry from :class:`ConversationViewNoteType`, the rest
from :class:`ConversationViewSettings`.
"""

from __future__ import annotations

from typing import Any

from pydantic import Field

from omnia.core.components.config.base import PersistedModel
from omnia.core.language.i18n import Text
from omnia.core.reviewer.placement.card_slot import SLOT_PLACEMENTS
from omnia.plugins.samples.sample.interview_speaking.conversation_view.button import (
    DEFAULT_POSITION,
)
from omnia.plugins.samples.sample.interview_speaking.conversation_view.spec import (
    DEFAULT_ANSWER_FIELD,
    DEFAULT_FALLBACK_FIELD,
    DEFAULT_PART_PREFIX,
    DEFAULT_QUESTION_FIELD,
    DEFAULT_STEP_PREFIX,
    DEFAULT_THREAD_PREFIX,
)


class ConversationViewNoteType(PersistedModel):
    """One entry of ``[thread_view] note_types``: Conversation View on ONE note type.

    The field names are plain strings, picked from the note type's fields; a blank one reads
    as its default (``spec.ThreadSpec.with_fields``).
    """

    enabled: bool = Field(
        False,
        title=Text("Show the button", "Hiện nút"),
        description=Text(
            "Show the 💬 button on this note type's cards that are in a thread.\n"
            "• Example: on for Interview Speaking, a card tagged thread::mock-01 shows 💬, "
            "which opens the whole conversation.",
            "Hiện nút 💬 trên các thẻ thuộc một cuộc hội thoại của note type này.\n"
            "• Ví dụ: bật cho Interview Speaking thì thẻ có tag thread::mock-01 hiện 💬, mở "
            "ra cả cuộc hội thoại.",
        ),
    )
    question_field: str = Field(
        DEFAULT_QUESTION_FIELD,
        title=Text("Question field", "Field câu hỏi"),
        renders_as="note_field",
        description=Text(
            "The field holding the interviewer's question (default: Prompt).\n"
            "• Example: Prompt, “Why did you choose a queue here?”, is said as the "
            "interviewer's turn.",
            "Field chứa câu hỏi của người phỏng vấn (mặc định: Prompt).\n"
            "• Ví dụ: Prompt, “Vì sao bạn chọn hàng đợi ở đây?”, được hiện là lượt của người "
            "phỏng vấn.",
        ),
    )
    answer_field: str = Field(
        DEFAULT_ANSWER_FIELD,
        title=Text("Answer field", "Field câu trả lời"),
        renders_as="note_field",
        description=Text(
            "The field holding your part of the answer (default: Answer).\n"
            "• Example: Answer is shown as your turn, right after the question.",
            "Field chứa phần câu trả lời của bạn (mặc định: Answer).\n"
            "• Ví dụ: Answer được hiện là lượt của bạn, ngay sau câu hỏi.",
        ),
    )
    fallback_field: str = Field(
        DEFAULT_FALLBACK_FIELD,
        title=Text("Fallback answer field", "Field câu trả lời dự phòng"),
        renders_as="note_field",
        description=Text(
            "Read when the answer field is empty or missing (default: Back).\n"
            "• Example: an older note with only Back still shows its answer in the thread.",
            "Được đọc khi field câu trả lời trống hoặc không có (mặc định: Back).\n"
            "• Ví dụ: một note cũ chỉ có Back vẫn hiện câu trả lời trong cuộc hội thoại.",
        ),
    )


class ConversationViewSettings(PersistedModel):
    """Settings for the reviewer's conversation button and panel, on every note type.

    The prefixes are plain strings: a blank one reads as its default
    (``spec.ThreadSpec.from_settings``), never as "match everything".

    The three flat ``*_field`` keys are what Conversation View read before it had entries per
    note type. They are kept and still read, as the fields of a note type without an entry of
    its own, but no longer drawn: a note type's entry decides its fields (ADR-040).
    """

    thread_prefix: str = Field(
        DEFAULT_THREAD_PREFIX,
        title=Text("Thread tag prefix", "Tiền tố tag cuộc hội thoại"),
        description=Text(
            "The start of the tag naming the thread a note belongs to.\n"
            "• thread:: (default): a note tagged thread::mock-01 is in the thread "
            "mock-01.\n"
            "• The button shows only on cards whose note has such a tag.",
            "Phần đầu của tag cho biết note thuộc cuộc hội thoại nào.\n"
            "• thread:: (mặc định): note có tag thread::mock-01 thuộc cuộc hội thoại "
            "mock-01.\n"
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
            "The field holding the interviewer's question (default: Prompt).\n"
            "• Example: Prompt, “Why did you choose a queue here?”, is said as the "
            "interviewer's turn.",
            "Field chứa câu hỏi của người phỏng vấn (mặc định: Prompt).\n"
            "• Ví dụ: Prompt, “Vì sao bạn chọn hàng đợi ở đây?”, được hiện là lượt của người "
            "phỏng vấn.",
        ),
    )
    answer_field: str = Field(
        DEFAULT_ANSWER_FIELD,
        title=Text("Answer field", "Field câu trả lời"),
        description=Text(
            "The field holding your part of the answer (default: Answer).\n"
            "• Example: Answer is shown as your turn, right after the question.",
            "Field chứa phần câu trả lời của bạn (mặc định: Answer).\n"
            "• Ví dụ: Answer được hiện là lượt của bạn, ngay sau câu hỏi.",
        ),
    )
    fallback_field: str = Field(
        DEFAULT_FALLBACK_FIELD,
        title=Text("Fallback answer field", "Field câu trả lời dự phòng"),
        description=Text(
            "Read when the answer field is empty or missing (default: Back).\n"
            "• Example: an older note with only Back still shows its answer in the thread.",
            "Được đọc khi field câu trả lời trống hoặc không có (mặc định: Back).\n"
            "• Ví dụ: một note cũ chỉ có Back vẫn hiện câu trả lời trong cuộc hội thoại.",
        ),
    )
    # A plain ``str`` with ``choices`` rather than a ``Literal`` (ADR-010): a place added by a
    # newer build must not make this one refuse the section; an unknown value reads as the slot
    # (``CardSlot.placement``). A corner stored by an earlier build is kept.
    position: str = Field(
        DEFAULT_POSITION,
        title=Text("Position", "Vị trí"),
        choices=SLOT_PLACEMENTS.values,
        choice_labels=SLOT_PLACEMENTS.labels,
        description=Text(
            "Where the 💬 button sits.\n"
            "• In the card (default): where the card template keeps a place for it, such as "
            "the end of the Interview Speaking sample's top row; its panel opens below it. "
            "On a card whose template has no such place, top left.\n"
            "• Or always a corner of the card area: top right, top left, bottom right or "
            "bottom left. It floats over the card without moving it; the top corners sit "
            "below Anki's flag and mark star.",
            "Nút 💬 nằm ở đâu.\n"
            "• Trong thẻ (mặc định): ở chỗ mà card template dành cho nó, ví dụ cuối hàng "
            "trên cùng của mẫu Interview Speaking; bảng của nó mở ra bên dưới. Ở thẻ có "
            "template không dành chỗ như vậy: trên bên trái.\n"
            "• Hoặc luôn ở một góc của vùng thẻ: trên bên phải, trên bên trái, dưới bên phải "
            "hoặc dưới bên trái. Nút nổi trên thẻ mà không đẩy thẻ đi; hai góc trên nằm dưới "
            "cờ và ngôi sao đánh dấu của Anki.",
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
    # ``Any`` values (ADR-010): an entry that is not a table must not fail the whole section and
    # switch the feature off everywhere. The resolver reads such an entry as none and keeps it.
    note_types: dict[str, Any] = Field(
        default_factory=dict,
        renders_as="note_type_map",
        entry_model=ConversationViewNoteType,
        title=Text("Note types", "Note type"),
        description=Text(
            "Per note type: whether the button shows, and which fields it reads.",
            "Theo từng note type: có hiện nút không, và đọc những field nào.",
        ),
    )
