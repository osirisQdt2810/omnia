"""Answer wordweb by voice's settings: one note type's entry, and the feature's section.

``[wordweb_voice]`` holds only a ``note_types`` map (ADR-040). Each entry is ONE toggle,
**Answer wordweb by voice**, and its children, which disappear while it is off (TODO 52). How
an answer is heard, checked, scored and said right or wrong is not here: it is Voice Answer's,
read from its settings for the wordweb card (its note type's, else its own), so nothing is
set twice (ADR-124).
"""

from __future__ import annotations

from typing import Any

from pydantic import Field

from omnia.core.components.config.base import PersistedModel
from omnia.core.language.i18n import Help, Text

#: The field the word family's sentence with a beep at the gap is in (AnkiVocabulary's).
DEFAULT_FAMILY_AUDIO_FIELD = "Relation (family cloze audio)"


class WordwebVoiceNoteType(PersistedModel):
    """One entry of ``[wordweb_voice] note_types``: the feature on ONE note type."""

    enabled: bool = Field(
        False,
        title=Text("Answer wordweb by voice", "Trả lời wordweb bằng giọng nói"),
        description=Help(
            what=Text(
                "The wordweb card asks its blanks aloud, one after another: the synonym, "
                "the opposite, then the word family; you say each word.",
                "Thẻ wordweb hỏi từng chỗ trống thành tiếng, lần lượt: từ đồng nghĩa, từ "
                "trái nghĩa, rồi word family; bạn nói từng từ.",
            ),
            why=Text(
                "Recall the word web hands-free, and let what you said grade the card.",
                "Nhớ lại mạng từ mà không cần tay, và để những gì bạn nói chấm điểm thẻ.",
            ),
            example=Text(
                "“Synonym, starts with S”: you say “sturdy” ✓; “Opposite, starts with "
                "F”: you say “weak” ✗, and it moves on to the word family.",
                "“Synonym, starts with S”: bạn nói “sturdy” ✓; “Opposite, starts with "
                "F”: bạn nói “weak” ✗, và nó chuyển sang word family.",
            ),
            details=(
                Text(
                    "The front plays the definition first; each blank accepts only the "
                    "word whose first letter it shows. A blank the note lacks is skipped.",
                    "Mặt trước phát định nghĩa trước; mỗi chỗ trống chỉ nhận đúng từ có "
                    "chữ cái đầu đang hiện. Chỗ trống mà note không có thì được bỏ qua.",
                ),
                Text(
                    "Listening, Bias recognition, the verdict and the grade bands are Voice "
                    "Answer's, as it is set for this note type.",
                    "Cách nghe, Bias recognition, câu đọc kết quả và các dải điểm là của "
                    "Voice Answer, theo cài đặt của nó cho note type này.",
                ),
            ),
            watch_out=Text(
                "Needs Voice Answer on, and switched off for the wordweb card (its On/Off "
                "icon in Voice Answer's Note types / cards); while this is on, Voice "
                "Answer's Note types / cards cannot open that card.",
                "Cần bật Voice Answer, và tắt nó cho thẻ wordweb (biểu tượng Bật/Tắt ở Note "
                "type / thẻ của Voice Answer); khi mục này bật, Note type / thẻ của Voice "
                "Answer không mở được thẻ đó.",
            ),
        ),
    )
    say_prompts: bool = Field(
        True,
        requires="enabled",
        title=Text("Say what each blank asks", "Đọc câu hỏi của từng chỗ trống"),
        description=Help(
            what=Text(
                "Before each blank a voice says what it asks and its first letter.",
                "Trước mỗi chỗ trống, một giọng đọc nói nó hỏi gì và chữ cái đầu.",
            ),
            why=Text(
                "You know which word to say without looking at the screen.",
                "Bạn biết phải nói từ nào mà không cần nhìn màn hình.",
            ),
            example=Text(
                "“Synonym, starts with S”, then “Opposite, starts with F”.",
                "“Synonym, starts with S”, rồi “Opposite, starts with F”.",
            ),
            watch_out=Text(
                "The word family always plays its sentence with a beep at the gap.",
                "Word family luôn phát câu của nó với tiếng bíp ở chỗ trống.",
            ),
        ),
    )
    family_audio_field: str = Field(
        DEFAULT_FAMILY_AUDIO_FIELD,
        requires="enabled",
        renders_as="note_field",
        title=Text("Word family sentence audio", "Audio câu word family"),
        description=Help(
            what=Text(
                "The field holding the word family's sentence spoken with a beep at the "
                "gap (default: Relation (family cloze audio)).",
                "Field chứa câu word family được đọc với tiếng bíp ở chỗ trống (mặc "
                "định: Relation (family cloze audio)).",
            ),
            why=Text(
                "You hear the sentence and say the word that fills the beep.",
                "Bạn nghe câu và nói từ lấp vào tiếng bíp.",
            ),
            watch_out=Text(
                "Empty on a note: “Word family: fill the gap” is said instead. Smart Notes "
                "makes it for every note (Generate on the field).",
                "Trống ở một note: thay vào đó đọc “Word family: fill the gap”. Smart Notes "
                "tạo nó cho mọi note (Generate ở field này).",
            ),
        ),
    )
    grade_card: bool = Field(
        True,
        requires="enabled",
        title=Text("Grade the card from the blanks", "Chấm thẻ theo các chỗ trống"),
        description=Help(
            what=Text(
                "The card's grade is the mean of the blanks' spoken scores, read by Voice "
                "Answer's grade bands for spoken answers.",
                "Điểm của thẻ là trung bình điểm nói của các chỗ trống, đọc theo các dải "
                "điểm cho câu trả lời nói của Voice Answer.",
            ),
            why=Text(
                "What you recalled out loud decides the grade, not the button you press.",
                "Những gì bạn nhớ và nói ra quyết định điểm, không phải nút bạn nhấn.",
            ),
            example=Text(
                "≈ 100% · ≠ 0% · ⟲ 90% → 63% · Hard (bands 50% / 80% / 95%).",
                "≈ 100% · ≠ 0% · ⟲ 90% → 63% · Hard (dải 50% / 80% / 95%).",
            ),
            watch_out=Text(
                "Off: what you said is only shown; your press grades the card.",
                "Tắt: những gì bạn nói chỉ được hiển thị; nút bạn nhấn chấm điểm thẻ.",
            ),
        ),
    )


class WordwebVoiceSettings(PersistedModel):
    """Answer wordweb by voice's section: its note types, each with its own toggle."""

    # ``Any`` values (ADR-010): an entry that is not a table must not fail the whole section.
    note_types: dict[str, Any] = Field(
        default_factory=dict,
        renders_as="note_type_map",
        entry_model=WordwebVoiceNoteType,
        title=Text("Note types it works on", "Các note type được áp dụng"),
        description=Help(
            what=Text(
                "Per note type: whether its wordweb card is answered by voice.",
                "Theo từng note type: thẻ wordweb của nó có được trả lời bằng giọng nói "
                "không.",
            ),
            why=Text(
                "Each note type keeps its own switch and field.",
                "Mỗi note type giữ công tắc và field riêng của nó.",
            ),
        ),
    )
