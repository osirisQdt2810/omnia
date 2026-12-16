"""One ticked card's setup in Voice Answer's "Fields per note type" (ADR-095) (pure).

:class:`NoteTypeFields` is the schema of one setup, drawn for each ticked card (or All cards)
of a note type, and the choice tables it shares with the settings model: the answer
languages and the recording modes, as the form shows them. Under Advanced (a group folded
behind its header): whether Voice Answer grades the card, and what it does once an answer is
written down (:mod:`~omnia.plugins.reviewing.voice_answer.cards.after_transcribing`). Answer
matching is global only.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from pydantic import Field

from omnia.core.components.config.base import PersistedModel
from omnia.core.components.config.fields import Group
from omnia.core.intelligence.providers.tts import LANGUAGES
from omnia.core.language.i18n import Text
from omnia.plugins.reviewing.voice_answer.cards import after_transcribing
from omnia.plugins.reviewing.voice_answer.matching.answer_source import (
    AUTO,
    MANUAL,
    MODES,
)

#: The languages an answer can be in, by code; "" first: let the model detect it. Borrowed
#: from the TTS voice list (codes and names Omnia already translates): the speech-to-text
#: engines take the same two-letter codes. A code that list drops is still kept and shown,
#: because ``language`` stays a plain ``str``.
ANSWER_LANGUAGES = ("", *(language["code"] for language in LANGUAGES))
LANGUAGE_LABELS = {
    "": Text("Detect automatically", "Tự nhận ra"),
    **{language["code"]: language["label"] for language in LANGUAGES},
}
#: A note type's own language: blank is the default language, set below the note types.
DEFAULT_LANGUAGE = Text("Default language", "Ngôn ngữ mặc định")
_ENTRY_LANGUAGE_LABELS = {**LANGUAGE_LABELS, "": DEFAULT_LANGUAGE}

#: How each recording mode reads on the form.
MODE_LABELS = {
    MANUAL: Text("Manual", "Thủ công"),
    AUTO: Text("Auto (hands-free)", "Tự động (rảnh tay)"),
}
#: The heading of a card setup's rarely changed settings, folded away until opened.
_ADVANCED = Group(Text("Advanced", "Nâng cao"), collapsible=True)
#: What an empty field choice means inside a note type's entry: no field at all.
_NO_FIELD = Text("(none)", "(không có)")


class NoteTypeFields(PersistedModel):
    """One ticked card's setup in :attr:`VoiceAnswerSettings.note_types` (or All cards').

    Its model answer and key phrases (required: without them the card is never graded), its
    language, and stemming. A blank answer or language means "work it out" (the card, the
    default language). Text values stay ``str`` and a blank answer is left out, as an older
    build reads them (ADR-010).
    """

    answer_fields: str = Field(
        "",
        title=Text("Model answer fields", "Field đáp án mẫu"),
        renders_as="note_fields",
        blank_label=Text("Detect from the card", "Tự nhận ra từ thẻ"),
        description=Text(
            "The fields holding the model answer, in order; their text is joined.\n"
            "• Detect from the card: on a cloze card, the hidden text; otherwise the first "
            "field the back of the card shows that its front does not.",
            "Các field chứa đáp án mẫu, theo thứ tự; nội dung của chúng được nối lại.\n"
            "• Tự nhận ra từ thẻ: ở thẻ cloze là phần chữ bị che; ở thẻ khác là field đầu "
            "tiên mà mặt sau hiện còn mặt trước thì không.",
        ),
    )
    key_phrases_field: str = Field(
        "KeyPhrases",
        title=Text("Key phrases field", "Field cụm từ khóa"),
        renders_as="note_field",
        blank_label=_NO_FIELD,
        required=True,
        description=Text(
            "The field listing the phrases a good answer uses (|| or one per line); any "
            "field, such as Word. (none): what you say is shown, never graded.",
            "Field liệt kê các cụm từ của một câu trả lời tốt (|| hoặc mỗi dòng một cụm); "
            "field nào cũng được, như Word. (không có): chỉ hiện, không bao giờ chấm.",
        ),
    )
    stem: bool = Field(
        True,
        title=Text("Reduce words to their stem", "Đưa về từ gốc"),
        description=Text(
            "On: word forms match (invest / invested / investing). Off: only the word itself "
            "counts, so “resilience” does not cover “resilient” (English answers).",
            "Bật: các dạng của từ đều khớp (invest / invested / investing). Tắt: chỉ đúng từ "
            "đó mới được tính, nên “resilience” không khớp “resilient” (câu trả lời tiếng Anh).",
        ),
    )
    language: str = Field(
        "",
        title=Text("Language", "Ngôn ngữ"),
        choices=ANSWER_LANGUAGES,
        choice_labels=_ENTRY_LANGUAGE_LABELS,
        description=Text(
            "The language this card is answered in.",
            "Ngôn ngữ dùng để trả lời thẻ này.",
        ),
    )
    # A plain ``str`` with ``choices`` (ADR-010); blank (the default) is left out of the stored
    # entry, and an unknown value reads as blank.
    mode: str = Field(
        "",
        title=Text("Mode", "Chế độ"),
        choices=("", *MODES),
        choice_labels={"": Text("As set above", "Như ở trên"), **MODE_LABELS},
        description=Text(
            "Whether this card listens hands-free. As set above: the Mode under Recording.",
            "Thẻ này có tự nghe (rảnh tay) hay không. Như ở trên: theo Chế độ trong phần Ghi "
            "âm.",
        ),
    )
    # The Advanced group: new keys (ADR-010), which an older build ignores. A value this
    # build does not know reads as the default.
    grades: bool = Field(
        True,
        title=Text(
            "Voice Answer grades this note type", "Voice Answer chấm note type này"
        ),
        section=_ADVANCED,
        description=Text(
            "Off: Voice Answer still listens, fills the box and shows its check, but sets no "
            "grade for these cards; another grader or your press decides.",
            "Tắt: Voice Answer vẫn nghe, điền ô đáp án và hiện phần kiểm tra, nhưng không chấm "
            "các thẻ này; bộ chấm khác hoặc nút bạn nhấn quyết định.",
        ),
    )
    submit_after_transcribing: bool = Field(
        True,
        title=after_transcribing.SHOW_TITLE,
        section=_ADVANCED,
        description=after_transcribing.SHOW_HELP,
    )
    on_silence: str = Field(
        after_transcribing.SHOW,
        title=after_transcribing.SILENCE_TITLE,
        choices=after_transcribing.SILENCE_CHOICES,
        choice_labels=after_transcribing.SILENCE_LABELS,
        section=_ADVANCED,
        requires="submit_after_transcribing",
        description=after_transcribing.SILENCE_HELP,
    )
