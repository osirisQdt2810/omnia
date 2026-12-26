"""Teacher's Note's settings: on or off and a model, for each note type and each of its cards.

``[teacher_note] note_types`` holds one entry per note type (ADR-040), and an entry's ``cards``
the cards that differ from it: another model, or no note at all. A model left on Omnia's default
follows it.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, NamedTuple

from pydantic import Field, ValidationError

from omnia.core.components.config.base import PersistedModel
from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import Help, Text

logger = get_logger("sample_library")


class ModelChoice(NamedTuple):
    """The text model asked: all blank is Omnia's default."""

    provider: str
    model: str
    mode: str


class TeacherNoteCard(PersistedModel):
    """One entry of a note type's ``cards``: the card template that has its own."""

    enabled: bool = Field(
        True,
        title=Text(
            "A teacher's note on this card", "Nhận xét của giáo viên trên thẻ này"
        ),
        description=Help(
            what=Text(
                "Whether a model reads the answers given on this card.",
                "Model có đọc các câu trả lời trên thẻ này không.",
            ),
            why=Text(
                "Keep the notes where you learn, and tick your own answers elsewhere.",
                "Giữ nhận xét ở thẻ bạn đang học, và tự đánh dấu ở các thẻ khác.",
            ),
            example=Text(
                "On for Ask 1, off for Talk 1.",
                "Bật cho Ask 1, tắt cho Talk 1.",
            ),
        ),
    )
    model: str = Field(
        "",
        renders_as="model_source",
        model_kind="text",
        provider_key="provider",
        mode_key="mode",
        offers_default=True,
        requires="enabled",
        title=Text("Model for this card", "Model cho thẻ này"),
        description=Help(
            what=Text(
                "The text model that reads the answers on this card.",
                "Model văn bản đọc các câu trả lời trên thẻ này.",
            ),
            why=Text(
                "A long talk may deserve a stronger model than a short answer.",
                "Một bài nói dài có thể cần model mạnh hơn một câu trả lời ngắn.",
            ),
            example=Text(
                "A fast model on Ask 1, a stronger one on Talk 2.",
                "Model nhanh cho Ask 1, model mạnh hơn cho Talk 2.",
            ),
        ),
    )
    #: The other two halves of :attr:`model`'s choice, saved with it.
    provider: str = Field("")
    mode: str = Field("")


class TeacherNoteNoteType(PersistedModel):
    """One entry of ``[teacher_note] note_types``: the feature on ONE note type."""

    enabled: bool = Field(
        False,
        title=Text(
            "A teacher's note on free answers",
            "Nhận xét của giáo viên cho câu trả lời tự do",
        ),
        description=Help(
            what=Text(
                "A model reads each answer you give in your own words: it ticks what the "
                "answer does and says what to fix.",
                "Model đọc từng câu bạn trả lời bằng lời của mình: đánh dấu những gì câu đó "
                "làm được và nói cần sửa gì.",
            ),
            why=Text(
                "No key can mark an answer that is your own.",
                "Không đáp án nào chấm được một câu trả lời của riêng bạn.",
            ),
            example=Text(
                "“I live there since three years”: answered first, no detail; say “I've lived "
                "there for three years”.",
                "“I live there since three years”: có trả lời ngay, thiếu chi tiết; hãy nói "
                "“I've lived there for three years”.",
            ),
            details=Text(
                "The ticks grade the answer, and you can change every one of them. Off, or "
                "with no model set up, you tick your answers yourself.",
                "Các dấu này chấm câu trả lời, và bạn đổi được từng dấu. Khi tắt, hoặc chưa "
                "có model, bạn tự đánh dấu câu trả lời của mình.",
            ),
            watch_out=Text(
                "Your words are sent to the model you choose, one request for each answer.",
                "Lời của bạn được gửi tới model bạn chọn, mỗi câu trả lời một lần gọi.",
            ),
        ),
    )
    model: str = Field(
        "",
        renders_as="model_source",
        model_kind="text",
        provider_key="provider",
        mode_key="mode",
        offers_default=True,
        requires="enabled",
        title=Text("Model that writes the note", "Model viết nhận xét"),
        description=Help(
            what=Text(
                "The text model that reads your answers on this note type.",
                "Model văn bản đọc các câu trả lời của bạn trên note type này.",
            ),
            why=Text(
                "The note comes a few seconds after each answer, so a fast model helps; one "
                "on your computer keeps your words there.",
                "Nhận xét đến vài giây sau mỗi câu trả lời, nên model nhanh sẽ dễ chịu hơn; "
                "model trên máy bạn thì giữ lời của bạn ở lại máy.",
            ),
            example=Text(
                "Omnia's default, or another model you have set up.",
                "Mặc định của Omnia, hoặc một model khác bạn đã thiết lập.",
            ),
        ),
    )
    #: The other two halves of :attr:`model`'s choice, saved with it.
    provider: str = Field("")
    mode: str = Field("")
    # ``Any`` values (ADR-010): an entry that is not a table must not fail the whole section.
    cards: dict[str, Any] = Field(
        default_factory=dict,
        renders_as="card_map",
        entry_model=TeacherNoteCard,
        requires="enabled",
        title=Text("Cards with their own model", "Thẻ có model riêng"),
        description=Help(
            what=Text(
                "The cards of this note type that use another model, or get no note.",
                "Các thẻ của note type này dùng model khác, hoặc không có nhận xét.",
            ),
            why=Text(
                "Every other card follows the model above.",
                "Mọi thẻ còn lại dùng model ở trên.",
            ),
        ),
    )

    def choice_for(self, card: str) -> ModelChoice | None:
        """The model asked on card template ``card``; None: no note is written there."""
        if not self.enabled:
            return None
        stored = self.cards.get(card)
        if not isinstance(stored, Mapping):
            return ModelChoice(self.provider, self.model, self.mode)
        try:
            own = TeacherNoteCard.parse_obj(dict(stored))
        except ValidationError:
            logger.warning("teacher_note: the settings of card %r do not parse", card)
            return ModelChoice(self.provider, self.model, self.mode)
        if not own.enabled:
            return None
        return ModelChoice(own.provider, own.model, own.mode)


class TeacherNoteSettings(PersistedModel):
    """Teacher's Note's section: its note types, each with its own switch and model."""

    # ``Any`` values (ADR-010): an entry that is not a table must not fail the whole section.
    note_types: dict[str, Any] = Field(
        default_factory=dict,
        renders_as="note_type_map",
        entry_model=TeacherNoteNoteType,
        title=Text("Note types it works on", "Các note type được áp dụng"),
        description=Help(
            what=Text(
                "Per note type: whether a model reads its free answers, and which one.",
                "Theo từng note type: model có đọc các câu trả lời tự do của nó không, và "
                "model nào.",
            ),
            why=Text(
                "Each note type keeps its own switch and its own model.",
                "Mỗi note type giữ công tắc riêng và model riêng của nó.",
            ),
        ),
    )
