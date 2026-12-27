"""Teacher's Note's settings, for each note type and each of its cards: on or off, a model, the
note's language and how much it says.

``[teacher_note] note_types`` holds one entry per note type (ADR-040), and an entry's ``cards``
the cards that differ from it, or get no note at all. A model left on Omnia's default follows it;
a card's language or length left blank is its note type's.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, NamedTuple

from pydantic import Field, ValidationError

from omnia.core.components.config.base import PersistedModel
from omnia.core.components.config.fields import Group
from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import Help, Text

logger = get_logger("sample_library")


THE_NOTE = Group(Text("The note", "Nhận xét"), requires="enabled")
FINE_TUNING = Group(Text("Fine tuning", "Tinh chỉnh"), requires="enabled")

#: The languages a note is written in; the last is the one Omnia's windows have.
ENGLISH = "en"
VIETNAMESE = "vi"
INTERFACE = "interface"
#: How many things to fix it names.
ONE = "one"
THREE = "three"

_LANGUAGES = {
    ENGLISH: Text("English", "Tiếng Anh"),
    VIETNAMESE: Text("Vietnamese", "Tiếng Việt"),
    INTERFACE: Text("Omnia's own", "Theo Omnia"),
}
_FIXES = {
    ONE: Text("One thing", "Một điều"),
    THREE: Text("Up to three", "Tối đa ba"),
}
AS_NOTE_TYPE = Text("As above", "Như trên")


class NoteStyle(NamedTuple):
    """How a note is written.

    Attributes:
        language: ``"en"`` or ``"vi"``.
        fixes: The most things to fix it names.
        own_words: The share of a better version that must be the learner's own words.
    """

    language: str = ENGLISH
    fixes: int = 1
    own_words: float = 0.3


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
    # Blank: as the note type has it, which an entry stored before these keys reads as too.
    language: str = Field(
        "",
        requires="enabled",
        choices=("", ENGLISH, VIETNAMESE, INTERFACE),
        choice_labels={"": AS_NOTE_TYPE, **_LANGUAGES},
        title=Text("Language of the note", "Ngôn ngữ của nhận xét"),
        description=Help(
            what=Text(
                "The language of what was good and what to fix on this card.",
                "Ngôn ngữ của điểm tốt và điều cần sửa trên thẻ này.",
            ),
            why=Text(
                "A card may need another language than the rest.",
                "Một thẻ có thể cần ngôn ngữ khác các thẻ còn lại.",
            ),
            example=Text(
                "English on Ask 1, Vietnamese on Draft 2.",
                "Tiếng Anh cho Ask 1, tiếng Việt cho Draft 2.",
            ),
        ),
    )
    fixes: str = Field(
        "",
        requires="enabled",
        choices=("", ONE, THREE),
        choice_labels={"": AS_NOTE_TYPE, **_FIXES},
        title=Text("Things to fix", "Điều cần sửa"),
        description=Help(
            what=Text(
                "How many things to fix the note names on this card, the most useful first.",
                "Nhận xét nêu bao nhiêu điều cần sửa trên thẻ này, điều hữu ích nhất trước.",
            ),
            why=Text(
                "A long text has room for more than a short answer.",
                "Bài dài thì nêu được nhiều hơn câu trả lời ngắn.",
            ),
            example=Text(
                "One on Ask 1, up to three on Draft 2.",
                "Một điều cho Ask 1, tối đa ba cho Draft 2.",
            ),
        ),
    )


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
        section=THE_NOTE,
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
    # Plain strings (ADR-010): a value this build does not know reads as the default.
    language: str = Field(
        ENGLISH,
        section=THE_NOTE,
        choices=(ENGLISH, VIETNAMESE, INTERFACE),
        choice_labels={**_LANGUAGES},
        title=Text("Language of the note", "Ngôn ngữ của nhận xét"),
        description=Help(
            what=Text(
                "The language of what was good and what to fix.",
                "Ngôn ngữ của điểm tốt và điều cần sửa.",
            ),
            why=Text(
                "In English it is practice too; in your own language nothing in it is missed.",
                "Bằng tiếng Anh thì bạn luyện thêm; bằng tiếng mẹ đẻ thì bạn không bỏ sót gì.",
            ),
            example=Text(
                "Vietnamese: “Hãy thêm một lý do sau câu trả lời”.",
                "Tiếng Việt: “Hãy thêm một lý do sau câu trả lời”.",
            ),
            details=Text(
                "The better version of your answer, and every quote of it, stay in English.",
                "Câu trả lời được nói hay hơn, và mọi chỗ trích lời bạn, vẫn bằng tiếng Anh.",
            ),
        ),
    )
    fixes: str = Field(
        ONE,
        section=THE_NOTE,
        choices=(ONE, THREE),
        choice_labels={**_FIXES},
        title=Text("Things to fix", "Điều cần sửa"),
        description=Help(
            what=Text(
                "How many things to fix the note names, the most useful first.",
                "Nhận xét nêu bao nhiêu điều cần sửa, điều hữu ích nhất trước.",
            ),
            why=Text(
                "One thing is easy to remember for the next answer; three suit a long text you will write again.",
                "Một điều thì dễ nhớ cho câu sau; ba điều hợp với bài dài mà bạn sẽ viết lại.",
            ),
            example=Text(
                "Up to three: the tense, a missing reason, and a word used twice.",
                "Tối đa ba: thì của động từ, thiếu lý do, và một từ dùng hai lần.",
            ),
        ),
    )
    # ``Any`` values (ADR-010): an entry that is not a table must not fail the whole section.
    cards: dict[str, Any] = Field(
        default_factory=dict,
        renders_as="card_map",
        entry_model=TeacherNoteCard,
        section=THE_NOTE,
        title=Text("Cards with their own settings", "Thẻ có cài đặt riêng"),
        description=Help(
            what=Text(
                "The cards of this note type that differ: another model, language or length, or "
                "no note.",
                "Các thẻ khác với note type này: model, ngôn ngữ hay độ dài khác, hoặc không "
                "có nhận xét.",
            ),
            why=Text(
                "Every other card follows what is set above.",
                "Mọi thẻ còn lại dùng cài đặt ở trên.",
            ),
        ),
    )

    own_words: float = Field(
        0.3,
        ge=0.0,
        le=0.9,
        step=0.05,
        format="percent",
        section=FINE_TUNING,
        title=Text("Your own words in “Better”", "Lời của bạn trong “Better”"),
        description=Help(
            what=Text(
                "“Better” is shown only when at least this share of it is your own words.",
                "“Better” chỉ hiện khi ít nhất tỉ lệ này là lời của chính bạn.",
            ),
            why=Text(
                "Higher keeps it your answer, not a model one. Lower shows it more often: "
                "useful when it is missing after short answers.",
                "Cao hơn thì vẫn là câu của bạn, không phải bài mẫu. Thấp hơn thì nó hiện "
                "thường hơn: hữu ích khi câu ngắn hay bị thiếu “Better”.",
            ),
            example=Text(
                "At 30%, a better version of ten words needs three of yours.",
                "Ở 30%, một câu “Better” mười từ cần ba từ của bạn.",
            ),
        ),
    )

    def choice_for(self, card: str) -> ModelChoice | None:
        """The model asked on card template ``card``; None: no note is written there."""
        if not self.enabled:
            return None
        own = self._own(card)
        if own is None:
            return ModelChoice(self.provider, self.model, self.mode)
        if not own.enabled:
            return None
        return ModelChoice(own.provider, own.model, own.mode)

    def style_for(self, card: str, interface: str = ENGLISH) -> NoteStyle:
        """How the notes on card template ``card`` are written; ``interface``: the language of
        Omnia's windows."""
        own = self._own(card) or TeacherNoteCard()
        language = own.language if own.language in _LANGUAGES else self.language
        if language == INTERFACE:
            language = interface
        fixes = own.fixes if own.fixes in _FIXES else self.fixes
        return NoteStyle(
            VIETNAMESE if language == VIETNAMESE else ENGLISH,
            3 if fixes == THREE else 1,
            self.own_words,
        )

    def _own(self, card: str) -> TeacherNoteCard | None:
        """What card template ``card`` has of its own; None: nothing this build can read."""
        stored = self.cards.get(card)
        if not isinstance(stored, Mapping):
            return None
        try:
            own: TeacherNoteCard = TeacherNoteCard.parse_obj(dict(stored))
        except ValidationError:
            logger.warning("teacher_note: the settings of card %r do not parse", card)
            return None
        return own


class TeacherNoteSettings(PersistedModel):
    """Teacher's Note's section: its note types, each with its own settings."""

    # ``Any`` values (ADR-010): an entry that is not a table must not fail the whole section.
    note_types: dict[str, Any] = Field(
        default_factory=dict,
        renders_as="note_type_map",
        entry_model=TeacherNoteNoteType,
        title=Text("Note types it works on", "Các note type được áp dụng"),
        description=Help(
            what=Text(
                "Per note type: whether a model reads its free answers, which one, and how it "
                "writes the note.",
                "Theo từng note type: model có đọc các câu trả lời tự do của nó không, model "
                "nào, và viết nhận xét ra sao.",
            ),
            why=Text(
                "Each note type keeps its own switch, model and wording.",
                "Mỗi note type giữ công tắc, model và cách viết riêng của nó.",
            ),
        ),
    )
