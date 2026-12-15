"""One ticked card's setup in Voice Answer's "Fields per note type" (ADR-095) (pure).

:class:`NoteTypeFields` is the schema of one setup, drawn for each ticked card (or All cards)
of a note type, and the choice tables it shares with the settings model: the answer
languages and the recording modes, as the form shows them. Under Advanced: whether Voice Answer
grades the card, what it does once an answer is written down
(:mod:`~omnia.plugins.reviewing.voice_answer.cards.after_transcribing`), and its own answer
matching (:mod:`~omnia.plugins.reviewing.voice_answer.cards.match_setup`).

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from typing import Any

from pydantic import Field

from omnia.core.components.config.base import PersistedModel
from omnia.core.intelligence.providers.tts import LANGUAGES
from omnia.core.language.i18n import Text
from omnia.plugins.reviewing.voice_answer.cards import after_transcribing
from omnia.plugins.reviewing.voice_answer.matching import grading, strategies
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
#: The heading of a card setup's rarely changed settings.
_ADVANCED = Text("Advanced", "Nâng cao")
#: The answer-matching values a card uses only with "Override answer matching" ticked.
_OVERRIDE: dict[str, Any] = {"section": _ADVANCED, "requires": "match_override"}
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
    # The Advanced group: new keys (ADR-010), which an older build ignores. Blank choices
    # read as the global setting; a value this build does not know reads as blank.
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
    submit_after_transcribing: str = Field(
        after_transcribing.AS_SET_ABOVE,
        title=Text(
            "Show the answer after transcribing", "Hiện đáp án sau khi chép lời"
        ),
        choices=after_transcribing.PARENT_CHOICES,
        choice_labels=after_transcribing.PARENT_LABELS,
        section=_ADVANCED,
        description=Text(
            "Whether this card flips once your words are written down. As set above: the "
            "setting under Recording.",
            "Thẻ này có tự lật khi lời bạn đã được chép xong không. Như ở trên: theo mục "
            "trong phần Ghi âm.",
        ),
    )
    on_silence: str = Field(
        after_transcribing.AS_SET_ABOVE,
        title=Text("When nothing is heard", "Khi không nghe thấy gì"),
        choices=(after_transcribing.AS_SET_ABOVE, *after_transcribing.SILENCE_CHOICES),
        choice_labels={
            after_transcribing.AS_SET_ABOVE: Text("As set above", "Như ở trên"),
            **after_transcribing.SILENCE_LABELS,
        },
        section=_ADVANCED,
        requires=f"submit_after_transcribing={after_transcribing.ON}",
        description=Text(
            "Hands-free, when you say nothing in time. A wrong answer still flips.",
            "Ở chế độ rảnh tay, khi bạn không nói gì kịp lúc. Trả lời sai vẫn lật thẻ.",
        ),
    )
    match_override: bool = Field(
        False,
        title=Text("Override answer matching", "Đặt riêng cách so đáp án"),
        section=_ADVANCED,
        description=Text(
            "On: this card's own matching and repair penalty below. Off: the settings under "
            "Answer matching and Grading.",
            "Bật: cách so đáp án và mức trừ khi tự sửa riêng của thẻ này, bên dưới. Tắt: theo "
            "phần Cách so đáp án và Chấm điểm.",
        ),
    )
    match_strategy: str = Field(
        strategies.DEFAULT_STRATEGY,
        title=Text("Answer matching", "Cách so đáp án"),
        choices=tuple(strategies.STRATEGIES),
        choice_labels=strategies.STRATEGIES.labels(),
        choice_help=strategies.STRATEGIES.help(),
        **_OVERRIDE,
    )
    max_attempts: int = Field(
        3,
        ge=1,
        le=10,
        title=Text("Tries allowed", "Số lần thử"),
        **_OVERRIDE,
        description=Text(
            "Tries per answer word that count, the right one included; more is a fail.",
            "Số lần thử cho mỗi từ của đáp án được tính, kể cả lần đúng; nhiều hơn là sai.",
        ),
    )
    match_coverage: float = Field(
        0.9,
        ge=0.5,
        le=1.0,
        title=Text("Sentence match", "Khớp câu"),
        format="percent",
        **_OVERRIDE,
        description=Text(
            "How much of a phrase or sentence answer you must say, in its order.",
            "Bạn phải nói được bao nhiêu phần của đáp án là cụm từ hoặc câu, theo đúng thứ tự.",
        ),
    )
    self_corrected_grade: str = Field(
        "hard",
        title=Text("Self-corrected answers", "Câu trả lời tự sửa"),
        choices=tuple(grading.SELF_CORRECTED_GRADES),
        choice_labels={"hard": Text("Hard", "Hard"), "good": Text("Good", "Good")},
        **_OVERRIDE,
        description=Text(
            "The highest grade of an answer found after repairs.",
            "Điểm cao nhất của câu trả lời đúng sau khi tự sửa.",
        ),
    )
    repair_step: int = Field(
        0,
        ge=0,
        le=5,
        title=Text(
            "One step lower every … repairs", "Thấp thêm một bậc sau mỗi … lần sửa"
        ),
        off_label=Text("Off", "Tắt"),
        on_value=2,
        **_OVERRIDE,
        description=Text(
            "A self-corrected answer drops one more grade for every this many repairs.",
            "Câu trả lời tự sửa bị hạ thêm một bậc sau mỗi chừng này lần sửa.",
        ),
    )
