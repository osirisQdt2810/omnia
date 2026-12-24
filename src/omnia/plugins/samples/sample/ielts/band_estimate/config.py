"""Band Estimate's settings: one note type's entry, and the feature's section.

``[band_estimate]`` holds the model asked, when it is asked, and a ``note_types`` map
(ADR-040). Each IELTS sample's manifest says which skill its note type examines.
"""

from __future__ import annotations

from typing import Any

from pydantic import Field

from omnia.core.components.config.base import PersistedModel
from omnia.core.language.i18n import Help, Text

#: What an Exam card examines.
WRITING = "writing"
SPEAKING = "speaking"
#: When the model is asked: at the button, or as soon as the back shows.
BUTTON = "button"
AUTO = "auto"


class BandEstimateNoteType(PersistedModel):
    """One entry of ``[band_estimate] note_types``: the feature on ONE note type."""

    enabled: bool = Field(
        False,
        title=Text("Estimate my band on the Exam card", "Ước lượng band ở thẻ Exam"),
        description=Help(
            what=Text(
                "The back of the Exam card shows an AI estimate of your band for each "
                "criterion, with up to three things to fix.",
                "Mặt sau thẻ Exam hiện band do AI ước lượng cho từng tiêu chí, kèm tối đa ba "
                "điểm cần sửa.",
            ),
            why=Text(
                "A second opinion to set beside the bands you give yourself.",
                "Một ý kiến thứ hai để đặt cạnh band bạn tự chấm.",
            ),
            example=Text(
                "Overall 6.5: Lexical Resource 6, because the same few words come back.",
                "Overall 6.5: Lexical Resource 6, vì lặp lại vài từ quen thuộc.",
            ),
            details=Text(
                "Speaking is transcribed by Voice Answer's speech model while you take the "
                "test, even if you never press the button. It needs Voice Answer on.",
                "Bài Speaking được model giọng nói của Voice Answer chép lại ngay trong lúc "
                "thi, kể cả khi bạn không bấm nút. Cần bật Voice Answer.",
            ),
            watch_out=Text(
                "An estimate, not an official score. It never grades the card.",
                "Chỉ là ước lượng, không phải điểm chính thức. Nó không bao giờ chấm thẻ.",
            ),
        ),
    )
    skill: str = Field(
        WRITING,
        requires="enabled",
        choices=(WRITING, SPEAKING),
        choice_labels={
            WRITING: Text("Writing", "Writing"),
            SPEAKING: Text("Speaking", "Speaking"),
        },
        title=Text("Skill it examines", "Kỹ năng được thi"),
        description=Help(
            what=Text(
                "Which criteria the answer is judged on. The IELTS samples set it.",
                "Bài làm được xét theo bộ tiêu chí nào. Các mẫu IELTS đã đặt sẵn.",
            ),
            why=Text(
                "Writing is read from what you typed, Speaking from what was heard.",
                "Writing đọc từ bài bạn gõ, Speaking từ những gì nghe được.",
            ),
            example=Text(
                "Speaking for the IELTS Speaking note type.",
                "Speaking cho note type IELTS Speaking.",
            ),
        ),
    )


class BandEstimateSettings(PersistedModel):
    """Band Estimate's section: the model, when it is asked, and its note types."""

    model: str = Field(
        "",
        renders_as="model_source",
        model_kind="text",
        provider_key="provider",
        mode_key="mode",
        offers_default=True,
        title=Text("Model that estimates", "Model ước lượng"),
        description=Help(
            what=Text(
                "The text model your answer is sent to, with its task.",
                "Model văn bản mà bài làm của bạn được gửi tới, kèm đề bài.",
            ),
            why=Text(
                "A stronger model judges more evenly; one on your computer keeps the "
                "answer there.",
                "Model mạnh hơn chấm đều tay hơn; model trên máy bạn giữ bài làm ở lại máy.",
            ),
            example=Text(
                "Omnia's default, or another model you have set up.",
                "Mặc định của Omnia, hoặc một model khác bạn đã thiết lập.",
            ),
            watch_out=Text(
                "Two models may differ by half a band or more: keep to one to compare "
                "your tests.",
                "Hai model có thể lệch nhau nửa band trở lên: hãy dùng một model để so sánh "
                "các lần thi.",
            ),
        ),
    )
    #: The other two halves of :attr:`model`'s choice, saved with it.
    provider: str = Field("")
    mode: str = Field("")
    # A plain string (ADR-010): a value this build does not know reads as the button.
    run: str = Field(
        BUTTON,
        choices=(BUTTON, AUTO),
        choice_labels={
            BUTTON: Text("When I press the button", "Khi tôi bấm nút"),
            AUTO: Text("When the back shows", "Khi mặt sau hiện ra"),
        },
        title=Text("When to estimate", "Khi nào ước lượng"),
        description=Help(
            what=Text(
                "Whether your answer is sent to the model at your press, or by itself as "
                "soon as the Exam card turns over.",
                "Bài làm được gửi tới model khi bạn bấm nút, hay tự gửi ngay khi thẻ Exam lật "
                "sang mặt sau.",
            ),
            why=Text(
                "With the button you rate yourself first, and pay only for the estimates "
                "you ask for.",
                "Với nút bấm, bạn tự chấm trước, và chỉ trả phí cho những lần bạn yêu cầu.",
            ),
            example=Text(
                "Tap your own bands, then press Estimate my band.",
                "Chọn band của bạn, rồi bấm Ước lượng band.",
            ),
        ),
    )
    # ``Any`` values (ADR-010): an entry that is not a table must not fail the whole section.
    note_types: dict[str, Any] = Field(
        default_factory=dict,
        renders_as="note_type_map",
        entry_model=BandEstimateNoteType,
        title=Text("Note types it works on", "Các note type được áp dụng"),
        description=Help(
            what=Text(
                "Per note type: whether its Exam card shows an estimate.",
                "Theo từng note type: thẻ Exam của nó có hiện ước lượng không.",
            ),
            why=Text(
                "Keep it for Writing and switch it off for Speaking, or the other way round.",
                "Giữ cho Writing và tắt cho Speaking, hoặc ngược lại.",
            ),
        ),
    )

    @property
    def automatic(self) -> bool:
        """Whether the estimate starts by itself."""
        return self.run == AUTO
