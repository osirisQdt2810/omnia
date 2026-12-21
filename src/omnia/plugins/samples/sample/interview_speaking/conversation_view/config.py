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
from omnia.core.language.i18n import Help, Text
from omnia.core.reviewer.placement.card_slot import SLOT_PLACEMENTS
from omnia.plugins.samples.sample.interview_speaking.conversation_view.button import (
    DEFAULT_POSITION,
)
from omnia.plugins.samples.sample.interview_speaking.conversation_view.spec import (
    DEFAULT_ANSWER_FIELD,
    DEFAULT_FALLBACK_FIELD,
    DEFAULT_FOLLOW_UPS_FIELD,
    DEFAULT_KEY_PHRASES_FIELD,
    DEFAULT_MOCK_FIELD,
    DEFAULT_PART_PREFIX,
    DEFAULT_QUESTION_FIELD,
    DEFAULT_RUBRIC_FIELD,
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
        description=Help(
            what=Text(
                "Show the 💬 button on this note type's cards that are in a thread.",
                "Hiện nút 💬 trên các thẻ thuộc một cuộc hội thoại của note type này.",
            ),
            why=Text(
                "One click opens the whole conversation the card belongs to.",
                "Một cú bấm mở ra cả cuộc hội thoại mà thẻ thuộc về.",
            ),
            example=Text(
                "On for Interview Speaking, a card tagged thread::mock-01 shows 💬, "
                "which opens the whole conversation.",
                "Bật cho Interview Speaking thì thẻ có tag thread::mock-01 hiện 💬, mở "
                "ra cả cuộc hội thoại.",
            ),
        ),
    )
    question_field: str = Field(
        DEFAULT_QUESTION_FIELD,
        requires="enabled",
        title=Text("Field with the question", "Field chứa câu hỏi"),
        renders_as="note_field",
        description=Help(
            what=Text(
                "The field holding the interviewer's question (default: Prompt).",
                "Field chứa câu hỏi của người phỏng vấn (mặc định: Prompt).",
            ),
            why=Text(
                "It is shown as the interviewer's turn.",
                "Nó được hiện là lượt của người phỏng vấn.",
            ),
            example=Text(
                "Prompt, “Why did you choose a queue here?”, is said as the "
                "interviewer's turn.",
                "Prompt, “Vì sao bạn chọn hàng đợi ở đây?”, được hiện là lượt của "
                "người phỏng vấn.",
            ),
        ),
    )
    answer_field: str = Field(
        DEFAULT_ANSWER_FIELD,
        requires="enabled",
        title=Text("Field with your answer", "Field chứa câu trả lời của bạn"),
        renders_as="note_field",
        description=Help(
            what=Text(
                "The field holding your part of the answer (default: Answer).",
                "Field chứa phần câu trả lời của bạn (mặc định: Answer).",
            ),
            why=Text(
                "It is shown as your turn, right after the question.",
                "Nó được hiện là lượt của bạn, ngay sau câu hỏi.",
            ),
        ),
    )
    fallback_field: str = Field(
        DEFAULT_FALLBACK_FIELD,
        requires="enabled",
        title=Text("Fallback answer field", "Field câu trả lời dự phòng"),
        renders_as="note_field",
        description=Help(
            what=Text(
                "Read when the answer field is empty or missing (default: Back).",
                "Được đọc khi field câu trả lời trống hoặc không có (mặc định: Back).",
            ),
            why=Text(
                "A note made before the answer field existed still has a turn.",
                "Note tạo trước khi có field câu trả lời vẫn có lượt của nó.",
            ),
            example=Text(
                "An older note with only Back still shows its answer in the thread.",
                "Một note cũ chỉ có Back vẫn hiện câu trả lời trong cuộc hội thoại.",
            ),
        ),
    )
    follow_ups_field: str = Field(
        DEFAULT_FOLLOW_UPS_FIELD,
        requires="enabled",
        title=Text("Field with the follow-ups", "Field chứa câu hỏi tiếp theo"),
        renders_as="note_field",
        description=Help(
            what=Text(
                "The field listing the questions that follow this one, split by || "
                "(default: FollowUps).",
                "Field liệt kê các câu hỏi tiếp theo, ngăn bằng || (mặc định: "
                "FollowUps).",
            ),
            why=Text(
                "You see where the interviewer may go next.",
                "Bạn thấy người phỏng vấn có thể hỏi tiếp điều gì.",
            ),
            example=Text(
                "“Why a queue? || What if it fills up?”: a question no note answers "
                "is listed with “no model answer yet”.",
                "“Vì sao dùng hàng đợi? || Nếu nó đầy thì sao?”: câu chưa note nào "
                "trả lời được liệt kê kèm “chưa có câu trả lời mẫu”.",
            ),
            details=Text(
                "A note with such a list shows 💬 even outside a thread.",
                "Note có danh sách như vậy hiện 💬 kể cả khi không thuộc cuộc hội "
                "thoại nào.",
            ),
        ),
    )
    key_phrases_field: str = Field(
        DEFAULT_KEY_PHRASES_FIELD,
        requires="enabled",
        title=Text("Key phrases field", "Field cụm từ khóa"),
        renders_as="note_field",
        description=Help(
            what=Text(
                "The field listing what a good answer says, split by || (default: "
                "KeyPhrases).",
                "Field liệt kê những gì một câu trả lời tốt nói tới, ngăn bằng || "
                "(mặc định: KeyPhrases).",
            ),
            why=Text(
                "The practice run says which of them you missed.",
                "Lượt luyện cho biết bạn bỏ sót cụm nào.",
            ),
            example=Text(
                "“p99 under 300 ms || read replicas”.",
                "“p99 dưới 300 ms || read replica”.",
            ),
        ),
    )
    mock_field: str = Field(
        DEFAULT_MOCK_FIELD,
        requires="enabled",
        title=Text(
            "Field marking a mock interview", "Field đánh dấu buổi phỏng vấn thử"
        ),
        renders_as="note_field",
        description=Help(
            what=Text(
                "A note that fills this field is a mock interview (default: MockCard, "
                "its minutes).",
                "Note có điền field này là một buổi phỏng vấn thử (mặc định: "
                "MockCard, số phút của nó).",
            ),
            why=Text(
                "💬 then shows the scenario, its rubric to tick and its pushbacks.",
                "Khi đó 💬 hiện tình huống, rubric để đánh dấu và các câu vặn lại.",
            ),
            example=Text(
                "MockCard = 45: a 45-minute mock interview.",
                "MockCard = 45: buổi phỏng vấn thử 45 phút.",
            ),
        ),
    )
    rubric_field: str = Field(
        DEFAULT_RUBRIC_FIELD,
        requires="enabled",
        title=Text("Field with the rubric", "Field chứa rubric"),
        renders_as="note_field",
        description=Help(
            what=Text(
                "A mock interview's rubric, one point per item, split by || (default: "
                "Back).",
                "Rubric của buổi phỏng vấn thử, mỗi mục một ý, ngăn bằng || (mặc "
                "định: Back).",
            ),
            why=Text(
                "You tick what your answer covered.",
                "Bạn đánh dấu những gì câu trả lời của bạn đã nói tới.",
            ),
            example=Text(
                "“clarify scope || size the traffic || name the trade-off”: three "
                "boxes to tick after you answer.",
                "“làm rõ phạm vi || ước lượng lưu lượng || nêu đánh đổi”: ba ô để "
                "đánh dấu sau khi bạn trả lời.",
            ),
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
        description=Help(
            what=Text(
                "The start of the tag naming the thread a note belongs to.",
                "Phần đầu của tag cho biết note thuộc cuộc hội thoại nào.",
            ),
            why=Text(
                "Notes sharing a thread tag are one conversation.",
                "Các note cùng tag cuộc hội thoại là một cuộc hội thoại.",
            ),
            example=Text(
                "thread:: (default): a note tagged thread::mock-01 is in the thread "
                "mock-01.",
                "thread:: (mặc định): note có tag thread::mock-01 thuộc cuộc hội "
                "thoại mock-01.",
            ),
            watch_out=Text(
                "The button shows only on cards whose note has such a tag.",
                "Nút chỉ hiện trên thẻ có note mang tag như vậy.",
            ),
        ),
    )
    step_prefix: str = Field(
        DEFAULT_STEP_PREFIX,
        title=Text("Turn tag prefix", "Tiền tố tag lượt"),
        description=Help(
            what=Text(
                "The start of the tag giving a note's turn: the interviewer's "
                "question number.",
                "Phần đầu của tag cho biết lượt của note: số thứ tự câu hỏi của người "
                "phỏng vấn.",
            ),
            why=Text(
                "The turns are shown in this order.",
                "Các lượt được hiện theo thứ tự này.",
            ),
            example=Text(
                "thread-step:: (default): thread-step::3 and thread-step::03 are both "
                "turn 3.",
                "thread-step:: (mặc định): thread-step::3 và thread-step::03 đều là "
                "lượt 3.",
            ),
        ),
    )
    part_prefix: str = Field(
        DEFAULT_PART_PREFIX,
        title=Text("Part tag prefix", "Tiền tố tag phần"),
        description=Help(
            what=Text(
                "The start of the tag giving which part of a long answer a note holds.",
                "Phần đầu của tag cho biết note giữ phần nào của một câu trả lời dài.",
            ),
            why=Text(
                "A long answer split over several notes reads as one turn, in order.",
                "Câu trả lời dài chia ra nhiều note được đọc như một lượt, theo thứ "
                "tự.",
            ),
            example=Text(
                "thread-part:: (default): thread-part::2 is the second part.",
                "thread-part:: (mặc định): thread-part::2 là phần thứ hai.",
            ),
            details=Text(
                "A step whose notes carry part tags lists only those (a note of it "
                "without one is a practice variant); a step without part tags lists "
                "every note.",
                "Lượt có note mang tag phần thì chỉ liệt kê các note đó (note không "
                "có tag là một biến thể để luyện); lượt không có tag phần liệt kê mọi "
                "note.",
            ),
        ),
    )
    question_field: str = Field(
        DEFAULT_QUESTION_FIELD,
        title=Text("Field with the question", "Field chứa câu hỏi"),
        description=Help(
            what=Text(
                "The field holding the interviewer's question (default: Prompt).",
                "Field chứa câu hỏi của người phỏng vấn (mặc định: Prompt).",
            ),
            why=Text(
                "It is shown as the interviewer's turn.",
                "Nó được hiện là lượt của người phỏng vấn.",
            ),
            example=Text(
                "Prompt, “Why did you choose a queue here?”, is said as the "
                "interviewer's turn.",
                "Prompt, “Vì sao bạn chọn hàng đợi ở đây?”, được hiện là lượt của "
                "người phỏng vấn.",
            ),
        ),
    )
    answer_field: str = Field(
        DEFAULT_ANSWER_FIELD,
        title=Text("Field with your answer", "Field chứa câu trả lời của bạn"),
        description=Help(
            what=Text(
                "The field holding your part of the answer (default: Answer).",
                "Field chứa phần câu trả lời của bạn (mặc định: Answer).",
            ),
            why=Text(
                "It is shown as your turn, right after the question.",
                "Nó được hiện là lượt của bạn, ngay sau câu hỏi.",
            ),
        ),
    )
    fallback_field: str = Field(
        DEFAULT_FALLBACK_FIELD,
        title=Text("Fallback answer field", "Field câu trả lời dự phòng"),
        description=Help(
            what=Text(
                "Read when the answer field is empty or missing (default: Back).",
                "Được đọc khi field câu trả lời trống hoặc không có (mặc định: Back).",
            ),
            why=Text(
                "A note made before the answer field existed still has a turn.",
                "Note tạo trước khi có field câu trả lời vẫn có lượt của nó.",
            ),
            example=Text(
                "An older note with only Back still shows its answer in the thread.",
                "Một note cũ chỉ có Back vẫn hiện câu trả lời trong cuộc hội thoại.",
            ),
        ),
    )
    # A plain ``str`` with ``choices`` rather than a ``Literal`` (ADR-010): a place added by a
    # newer build must not make this one refuse the section; an unknown value reads as the slot
    # (``CardSlot.placement``). A corner stored by an earlier build is kept.
    position: str = Field(
        DEFAULT_POSITION,
        title=Text("Where the 💬 button sits", "Nút 💬 nằm ở đâu"),
        choices=SLOT_PLACEMENTS.values,
        choice_labels=SLOT_PLACEMENTS.labels,
        description=Help(
            what=Text(
                "Where the 💬 button sits.",
                "Nút 💬 nằm ở đâu.",
            ),
            why=Text(
                "Keep it where you look, without covering your card.",
                "Đặt nó ở chỗ bạn hay nhìn, mà không che thẻ.",
            ),
            details=(
                Text(
                    "In the card (default): where the card template keeps a place for "
                    "it, such as the end of the Interview Speaking sample's top row; "
                    "its panel opens below it. On a card whose template has no such "
                    "place, top left.",
                    "Trong thẻ (mặc định): ở chỗ mà card template dành cho nó, ví dụ "
                    "cuối hàng trên cùng của mẫu Interview Speaking; bảng của nó mở "
                    "ra bên dưới. Ở thẻ có template không dành chỗ như vậy: trên bên "
                    "trái.",
                ),
                Text(
                    "Or always a corner of the card area: top right, top left, bottom "
                    "right or bottom left. It floats over the card without moving it.",
                    "Hoặc luôn ở một góc của vùng thẻ: trên bên phải, trên bên trái, "
                    "dưới bên phải hoặc dưới bên trái. Nút nổi trên thẻ mà không đẩy "
                    "thẻ đi.",
                ),
            ),
            watch_out=Text(
                "The top corners sit below Anki's flag and mark star.",
                "Hai góc trên nằm dưới cờ và ngôi sao đánh dấu của Anki.",
            ),
        ),
    )
    show_later_turns: bool = Field(
        True,
        title=Text("Show what comes after this card", "Hiện những gì sau thẻ này"),
        description=Help(
            what=Text(
                "Open the panel with the whole conversation shown: the later parts of "
                "this card's answer and the later steps.",
                "Mở bảng với cả cuộc hội thoại đã hiện: các phần sau trong câu trả "
                "lời của thẻ và các lượt sau.",
            ),
            why=Text(
                "Read the conversation to the end in one go.",
                "Đọc cuộc hội thoại tới hết một lượt.",
            ),
            example=Text(
                "On (default): Q1 → A1 → Q2 → A2 … to the end.",
                "Bật (mặc định): Q1 → A1 → Q2 → A2 … tới hết.",
            ),
            details=Text(
                "Off: what comes after this card waits behind Show the rest.",
                "Tắt: những gì sau thẻ này nằm sau nút Xem phần còn lại.",
            ),
            watch_out=Text(
                "Never this card's own answer: on the question side it stays behind "
                "Show the rest.",
                "Không bao giờ hiện câu trả lời của chính thẻ này: ở mặt câu hỏi, nó "
                "vẫn nằm sau nút Xem phần còn lại.",
            ),
        ),
    )
    hide_unreached_answers: bool = Field(
        False,
        title=Text(
            "Hide answers of steps I haven't reached",
            "Ẩn câu trả lời của các lượt tôi chưa tới",
        ),
        description=Help(
            what=Text(
                "The answers of steps you have not studied yet (still new, or held by "
                "Study Path) wait behind Show the rest; their questions stay shown.",
                "Câu trả lời của các lượt bạn chưa học (còn mới, hoặc Study Path đang "
                "giữ) nằm sau nút Xem phần còn lại; câu hỏi vẫn hiện.",
            ),
            why=Text(
                "You do not read an answer before you have learned to give it.",
                "Bạn không đọc trước câu trả lời khi chưa học cách nói nó.",
            ),
            example=Text(
                "On Q2's card, Q5 is still locked: you read “Q5: how would you shard "
                "it?”, and its answer only when you click Show the rest.",
                "Ở thẻ của Q2, Q5 còn bị khóa: bạn đọc “Q5: bạn chia shard thế nào?”, "
                "và chỉ thấy câu trả lời khi bấm Xem phần còn lại.",
            ),
            watch_out=Text(
                "Off (default): every answer is shown, so you can read ahead.",
                "Tắt (mặc định): mọi câu trả lời đều hiện, nên bạn đọc trước được.",
            ),
        ),
    )
    # ``Any`` values (ADR-010): an entry that is not a table must not fail the whole section and
    # switch the feature off everywhere. The resolver reads such an entry as none and keeps it.
    note_types: dict[str, Any] = Field(
        default_factory=dict,
        renders_as="note_type_map",
        entry_model=ConversationViewNoteType,
        title=Text("Note types it works on", "Các note type được áp dụng"),
        description=Help(
            what=Text(
                "Per note type: whether the button shows, and which fields it reads.",
                "Theo từng note type: có hiện nút không, và đọc những field nào.",
            ),
            why=Text(
                "Each note type keeps its own field names.",
                "Mỗi note type giữ tên field riêng của nó.",
            ),
        ),
    )
