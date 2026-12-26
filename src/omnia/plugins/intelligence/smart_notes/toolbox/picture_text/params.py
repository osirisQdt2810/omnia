"""What a picture_text step is configured with (:class:`PictureTextParams`)."""

from __future__ import annotations

from pydantic import Field

from omnia.core.components.config.base import PersistedModel
from omnia.core.language.i18n import Help, Text

#: The languages an omnia-infer reads in pictures (ISO 639-1), the default first.
LANGUAGES = {
    "en": Text("English", "Tiếng Anh"),
    "vi": Text("Vietnamese", "Tiếng Việt"),
}
DEFAULT_LANGUAGE = "en"


class PictureTextParams(PersistedModel):
    """The ``picture_text`` tool's per-field options (persisted and synced, ADR-010)."""

    picture_field: str = Field(
        "",
        title=Text("Field with the picture", "Field chứa ảnh"),
        description=Help(
            what=Text(
                "Field holding the picture to read.",
                "Field chứa ảnh cần đọc.",
            ),
            why=Text(
                "The words on it fill this field. Several pictures are read in order.",
                "Chữ trên ảnh được điền vào field này. Nếu có nhiều ảnh, chúng được đọc lần "
                "lượt.",
            ),
            watch_out=Text(
                "PNG and JPEG pictures saved in Anki only, not a link to one on the web.",
                "Chỉ đọc ảnh PNG và JPEG đã lưu trong Anki, không đọc liên kết tới ảnh trên "
                "mạng.",
            ),
        ),
    )
    language: str = Field(
        DEFAULT_LANGUAGE,
        title=Text("Language of the text", "Ngôn ngữ của chữ"),
        description=Help(
            what=Text(
                "The language written in the picture.",
                "Ngôn ngữ của chữ trong ảnh.",
            ),
            why=Text(
                "The model reads the letters and accents of this language.",
                "Model đọc chữ cái và dấu của ngôn ngữ này.",
            ),
            watch_out=Text(
                "Vietnamese needs an omnia-infer running on a Mac.",
                "Tiếng Việt cần một omnia-infer chạy trên máy Mac.",
            ),
        ),
        # Not a Literal: a language a newer release added must stay loadable here (ADR-010).
        enum=list(LANGUAGES),
        enum_labels=list(LANGUAGES.values()),
    )
