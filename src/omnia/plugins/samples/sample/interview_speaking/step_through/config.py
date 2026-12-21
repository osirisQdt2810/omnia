"""Step-through's settings: the feature-wide ones, and one note type's entry.

``[step_through]`` holds the word that moves on by voice and whether weak parts are remembered,
the same on every note type, and a ``note_types`` map whose entries say, per note type, whether
long answers are stepped through and which fields hold the parts, the answer and its key phrases
(ADR-040). The Sample Library draws both.
"""

from __future__ import annotations

from typing import Any

from pydantic import Field

from omnia.core.components.config.base import PersistedModel
from omnia.core.language.i18n import Help, Text

#: The fields Interview Speaking keeps them in.
DEFAULT_PARTS_FIELD = "Parts"
DEFAULT_ANSWER_FIELD = "Answer"
DEFAULT_KEY_PHRASES_FIELD = "KeyPhrases"
DEFAULT_FORMAT_FIELD = "Format"
DEFAULT_GROUP_FIELD = "Topic"
#: The word that moves on by voice, besides "done".
DEFAULT_TRIGGER_WORD = "next"


class StepThroughNoteType(PersistedModel):
    """One entry of ``[step_through] note_types``: Step-through on ONE note type.

    The field names are plain strings, picked from the note type's fields; a blank one reads as
    its default.
    """

    enabled: bool = Field(
        False,
        title=Text("Step through long answers", "Đi qua từng phần của câu trả lời dài"),
        description=Help(
            what=Text(
                "Ask a long answer one part at a time on the front: answer a part, "
                "reveal it with its score, then the next.",
                "Hỏi một câu trả lời dài từng phần một ở mặt trước: trả lời một phần, "
                "xem phần đó kèm điểm, rồi tới phần sau.",
            ),
            why=Text(
                "A long answer is easier to recall, and to grade, part by part.",
                "Câu trả lời dài dễ nhớ lại, và dễ chấm, hơn khi đi từng phần.",
            ),
            example=Text(
                "A 4-part answer asks ① first; → or Next reveals ① and asks ②; after "
                "④ the card shows ① 100% · ② 80% · ③ 0% · ④ 90% → 64% · Hard.",
                "Câu trả lời 4 phần hỏi ① trước; → hoặc Next hiện ① và hỏi ②; sau ④ "
                "thẻ hiện ① 100% · ② 80% · ③ 0% · ④ 90% → 64% · Hard.",
            ),
            watch_out=Text(
                "Short answers are asked whole, as before.",
                "Câu trả lời ngắn vẫn được hỏi cả câu như trước.",
            ),
        ),
    )
    parts_field: str = Field(
        DEFAULT_PARTS_FIELD,
        requires="enabled",
        title=Text(
            "Field with the answer's parts", "Field chứa các phần của câu trả lời"
        ),
        renders_as="note_field",
        description=Help(
            what=Text(
                "The field holding the answer's parts, split by || (default: Parts).",
                "Field chứa các phần của câu trả lời, ngăn bằng || (mặc định: Parts).",
            ),
            why=Text(
                "You decide where one part ends and the next begins.",
                "Bạn quyết định một phần kết thúc và phần sau bắt đầu ở đâu.",
            ),
            example=Text(
                "“Without a cache, reads hit the database. || With one, p99 drops to "
                "20 ms.”: two parts.",
                "“Không có cache, lượt đọc đi thẳng vào database. || Có cache, p99 "
                "giảm còn 20 ms.”: hai phần.",
            ),
            watch_out=Text(
                "Without it, an answer over 40 words is cut into groups of sentences.",
                "Không có field này, câu trả lời dài hơn 40 từ được chia thành các "
                "nhóm câu.",
            ),
        ),
    )
    answer_field: str = Field(
        DEFAULT_ANSWER_FIELD,
        requires="enabled",
        title=Text("Field with the whole answer", "Field chứa cả câu trả lời"),
        renders_as="note_field",
        description=Help(
            what=Text(
                "The field holding the whole answer, read when Parts is empty "
                "(default: Answer).",
                "Field chứa cả câu trả lời, được đọc khi Parts trống (mặc định: "
                "Answer).",
            ),
            why=Text(
                "A note without parts is still stepped through, cut into groups of "
                "sentences.",
                "Note không có các phần vẫn được đi từng phần, chia thành các nhóm "
                "câu.",
            ),
            example=Text(
                "A 120-word Answer with no Parts is asked in about five parts.",
                "Một Answer 120 từ không có Parts được hỏi thành khoảng năm phần.",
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
                "Each part is graded by the key phrases it holds.",
                "Mỗi phần được chấm theo các cụm từ khóa nằm trong nó.",
            ),
            example=Text(
                "“p99 || read replicas”: a part that says p99 is graded on p99.",
                "“p99 || read replica”: phần nào nói tới p99 thì được chấm theo p99.",
            ),
        ),
    )


class StepThroughSettings(PersistedModel):
    """Settings for stepping through long answers, on every note type."""

    trigger_word: str = Field(
        DEFAULT_TRIGGER_WORD,
        title=Text("Word that moves on", "Từ để sang phần sau"),
        description=Help(
            what=Text(
                "Say this word at the end of a part to reveal it and move on, as → or "
                "Next does (with Voice Answer on).",
                "Nói từ này ở cuối một phần để xem phần đó và sang phần sau, như → "
                "hoặc Next (khi bật Voice Answer).",
            ),
            why=Text(
                "Step through a long answer without touching the keyboard.",
                "Đi qua câu trả lời dài mà không chạm bàn phím.",
            ),
            example=Text(
                "“…so reads drop to 20 ms. Next.” reveals the part and asks the next "
                "one.",
                "“…nên lượt đọc giảm còn 20 ms. Next.” hiện phần đó và hỏi phần sau.",
            ),
            details=Text(
                "Default: next. “done” always works too.",
                "Mặc định: next. “done” lúc nào cũng dùng được.",
            ),
        ),
    )
    remember_weak_parts: bool = Field(
        False,
        title=Text("Remember weak parts", "Nhớ các phần còn yếu"),
        description=Help(
            what=Text(
                "Keep each part's last score on the card, and ask the weakest part "
                "one form easier next time.",
                "Giữ điểm lần trước của từng phần trên thẻ, và lần sau hỏi phần yếu "
                "nhất ở dạng dễ hơn một bậc.",
            ),
            why=Text(
                "The part you struggle with gets help until it is learned.",
                "Phần bạn còn vấp được trợ giúp cho tới khi thuộc.",
            ),
            example=Text(
                "③ scored 30% last time and the card is asked by typing: ③ shows a "
                "cue instead.",
                "Lần trước ③ được 30% và thẻ đang được hỏi bằng cách gõ: ③ sẽ hiện "
                "cue thay vào đó.",
            ),
            watch_out=Text(
                "Off (default): every part is asked the same way.",
                "Tắt (mặc định): mọi phần được hỏi như nhau.",
            ),
        ),
    )
    # ``Any`` values (ADR-010): an entry that is not a table must not fail the whole section.
    note_types: dict[str, Any] = Field(
        default_factory=dict,
        renders_as="note_type_map",
        entry_model=StepThroughNoteType,
        title=Text("Note types it works on", "Các note type được áp dụng"),
        description=Help(
            what=Text(
                "Per note type: whether long answers are stepped through, and which "
                "fields it reads.",
                "Theo từng note type: có đi qua từng phần của câu trả lời dài không, "
                "và đọc những field nào.",
            ),
            why=Text(
                "Each note type keeps its own field names.",
                "Mỗi note type giữ tên field riêng của nó.",
            ),
        ),
    )
