"""A settings model with a note-type map kept per card (``by_card``, ADR-095), for the kit's tests.

Voice Answer shipped the only such map until its settings moved to the shared Note types / cards
editor; the map control still offers it, so its tests draw this stand-in: a switch first (what a
test touches to make the form dirty), then the map, whose entry is the setup Voice Answer's map
held (its fields, a required key phrases field, an Advanced group).
"""

from __future__ import annotations

from typing import Any

from pydantic import Field

from omnia.core.components.config.base import PersistedModel
from omnia.core.components.config.fields import Group
from omnia.core.intelligence.providers.tts import LANGUAGES
from omnia.core.language.i18n import Text

_ADVANCED = Group(Text("Advanced", "Nâng cao"), collapsible=True)


class CardSetup(PersistedModel):
    """One ticked card's setup."""

    answer_fields: str = Field(
        "",
        title=Text("Model answer fields", "Field đáp án mẫu"),
        renders_as="note_fields",
        blank_label=Text("Detect from the card", "Tự nhận ra từ thẻ"),
        description=Text("The model answer's fields.", "Các field của đáp án mẫu."),
    )
    key_phrases_field: str = Field(
        "KeyPhrases",
        title=Text("Key phrases field", "Field cụm từ khóa"),
        renders_as="note_field",
        blank_label=Text("(none)", "(không có)"),
        required=True,
        description=Text("The key phrases' field.", "Field cụm từ khóa."),
    )
    stem: bool = Field(
        True,
        title=Text("Reduce words to their stem", "Đưa về từ gốc"),
        description=Text("Word forms match.", "Các dạng của từ đều khớp."),
    )
    language: str = Field(
        "",
        title=Text("Language", "Ngôn ngữ"),
        choices=("", *(language["code"] for language in LANGUAGES)),
        description=Text("The card's language.", "Ngôn ngữ của thẻ."),
    )
    mode: str = Field(
        "",
        title=Text("Mode", "Chế độ"),
        choices=("", "manual", "auto"),
        description=Text("How it records.", "Cách ghi âm."),
    )
    grades: bool = Field(
        True,
        title=Text("Grades", "Chấm"),
        section=_ADVANCED,
        description=Text("Whether it grades.", "Có chấm hay không."),
    )
    submit_after_transcribing: bool = Field(
        True,
        title=Text("Show the answer", "Hiện đáp án"),
        section=_ADVANCED,
        description=Text("Flips by itself.", "Tự lật."),
    )
    on_silence: str = Field(
        "show",
        title=Text("When nothing is heard", "Khi không nghe thấy gì"),
        choices=("show", "stay"),
        section=_ADVANCED,
        requires="submit_after_transcribing",
        description=Text("Hands-free silence.", "Im lặng khi rảnh tay."),
    )


class CardMapSettings(PersistedModel):
    """A switch, then the per-card map."""

    show_button: bool = Field(
        True,
        title=Text("Show the button", "Hiện nút"),
        description=Text("A button.", "Một nút."),
    )
    note_types: dict[str, Any] = Field(
        default_factory=dict,
        title=Text("Fields per note type", "Field theo từng note type"),
        renders_as="note_type_map",
        entry_model=CardSetup,
        by_card=True,
        description=Text("Each note type's cards.", "Các thẻ của mỗi note type."),
    )
