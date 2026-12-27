"""Add Tapes' settings: one note type's entry, and the feature's section ``[add_tapes]``."""

from __future__ import annotations

from typing import Any

from pydantic import Field

from omnia.core.components.config.base import PersistedModel
from omnia.core.language.i18n import Help, Text


class AddTapesNoteType(PersistedModel):
    """One entry of ``[add_tapes] note_types``: the feature on ONE note type."""

    enabled: bool = Field(
        False,
        title=Text("Add tapes to this note type", "Thêm băng vào note type này"),
        description=Help(
            what=Text(
                "Add tapes… makes notes of this note type.",
                "Thêm băng… tạo note thuộc note type này.",
            ),
            why=Text(
                "Listening questions you have already become tapes to write down.",
                "Các câu hỏi nghe bạn đã có trở thành băng để chép chính tả.",
            ),
            watch_out=Text(
                "It needs the fields of the Dictation Notebook sample.",
                "Cần có các field của mẫu Dictation Notebook.",
            ),
        ),
    )


class AddTapesSettings(PersistedModel):
    """Add Tapes' section: who hears, who chooses, and where the tapes go."""

    compare: bool = Field(
        True,
        title=Text("Compare the text with the sound", "So lời với âm thanh"),
        description=Help(
            what=Text(
                "A speech model hears every sound, and the lines that say something else are "
                "shown to you first.",
                "Model giọng nói nghe từng âm thanh, và những câu nói khác đi được đưa cho bạn "
                "xem trước.",
            ),
            why=Text(
                "Old scripts have typing errors, and a dictation marks you wrong for them.",
                "Lời chép cũ hay có lỗi gõ, và chính tả sẽ chấm bạn sai vì chúng.",
            ),
            example=Text(
                "Written “rowing home against the tied”, said “against the tide”.",
                "Viết “rowing home against the tied”, nói “against the tide”.",
            ),
        ),
    )
    speech_model: str = Field(
        "",
        renders_as="model_source",
        model_kind="stt",
        provider_key="speech_provider",
        mode_key="speech_mode",
        offers_default=True,
        requires="compare",
        title=Text("Model that listens", "Model nghe"),
        description=Help(
            what=Text(
                "The speech model that hears each sound once.",
                "Model giọng nói nghe mỗi âm thanh một lần.",
            ),
            why=Text(
                "A bigger model mishears less, so there is less for you to look at.",
                "Model lớn nghe nhầm ít hơn, nên bạn phải xem lại ít hơn.",
            ),
            watch_out=Text(
                "A cloud model is sent the sounds; one on your computer keeps them there.",
                "Model trên đám mây sẽ nhận các âm thanh; model trên máy bạn thì giữ chúng lại.",
            ),
        ),
    )
    #: The other two halves of :attr:`speech_model`'s choice, saved with it.
    speech_provider: str = Field("")
    speech_mode: str = Field("")
    text_model: str = Field(
        "",
        renders_as="model_source",
        model_kind="text",
        provider_key="text_provider",
        mode_key="text_mode",
        offers_default=True,
        title=Text("Model that names and marks", "Model đặt tên và chọn cụm từ"),
        description=Help(
            what=Text(
                "The text model that chooses the key phrase of each line and gives each tape a "
                "title.",
                "Model văn bản chọn cụm từ chính của từng câu và đặt tiêu đề cho từng băng.",
            ),
            why=Text(
                "It picks what is worth learning; without one a simple rule takes what follows "
                "“is” or “are”.",
                "Nó chọn phần đáng học; không có model thì một quy tắc đơn giản lấy phần đứng "
                "sau “is” hay “are”.",
            ),
        ),
    )
    #: The other two halves of :attr:`text_model`'s choice, saved with it.
    text_provider: str = Field("")
    text_mode: str = Field("")
    parent_deck: str = Field(
        "",
        renders_as="deck",
        blank_label=Text("(the deck Dictation Notebook)", "(deck Dictation Notebook)"),
        title=Text("New tapes go under", "Băng mới nằm trong"),
        description=Help(
            what=Text(
                "The tapes made from a deck become a deck of the same name inside this one.",
                "Băng làm từ một deck thành một deck cùng tên nằm trong deck này.",
            ),
            why=Text(
                "Your tapes sit beside the other decks you study.",
                "Băng của bạn nằm cạnh những deck khác bạn đang học.",
            ),
        ),
    )
    # ``Any`` values (ADR-010): an entry that is not a table must not fail the whole section.
    note_types: dict[str, Any] = Field(
        default_factory=dict,
        renders_as="note_type_map",
        entry_model=AddTapesNoteType,
        title=Text("Note types it works on", "Các note type được áp dụng"),
        description=Help(
            what=Text(
                "The note type new tapes are added as.",
                "Note type dùng cho các băng mới.",
            ),
            why=Text(
                "Dictation Notebook is set up for it; the first one switched on is used.",
                "Dictation Notebook đã được thiết lập sẵn; note type đầu tiên được bật sẽ được "
                "dùng.",
            ),
        ),
    )
