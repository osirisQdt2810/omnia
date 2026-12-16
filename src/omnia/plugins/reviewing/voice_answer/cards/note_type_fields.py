"""The settings of what a card is answered with: its fields, its words, what it does (pure).

Each field here is assigned to its key in Voice Answer's settings model, beside every other
setting a note type or one card of it may have its own of (``per_note_type=True``, through the
shared Note types / cards button; ADR-090, ADR-098), in the group of the flow it acts in
(:mod:`.sections`). The global value is what every card reads until its note type, or the card
itself, is customised there.

- Whether Voice Answer listens on the card at all (``answer_by_voice``, Listening): off on a
  note type and on for one of its cards answers that card only.
- Its model answer fields (Answer matching), its key phrases field and stemming (Key phrase
  matching).
- Whether Voice Answer grades the card (Grading), and what it does once an answer is written
  down (After answering, :mod:`~omnia.plugins.reviewing.voice_answer.cards.after_transcribing`).

Also the choice tables the settings share: the answer languages and the recording modes.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from pydantic import Field

from omnia.core.intelligence.providers.tts import LANGUAGES
from omnia.core.language.i18n import Text
from omnia.plugins.reviewing.voice_answer.cards import after_transcribing, sections
from omnia.plugins.reviewing.voice_answer.matching.answer_source import (
    AUTO,
    DEFAULT_KEY_PHRASES_FIELD,
    MANUAL,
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

#: How each recording mode reads on the form.
MODE_LABELS = {
    MANUAL: Text("Manual", "Thủ công"),
    AUTO: Text("Auto (hands-free)", "Tự động (rảnh tay)"),
}
#: What an empty field choice means: no field at all.
_NO_FIELD = Text("(none)", "(không có)")

ANSWER_BY_VOICE = Field(
    True,
    per_note_type=True,
    title=Text("Answer by voice", "Trả lời bằng giọng nói"),
    section=sections.LISTENING,
    description=Text(
        "Whether Voice Answer listens on these cards.\n"
        "• To answer only one card of a note type by voice: Note types / cards → the note "
        "type → turn this off; then its card (for example mean2word) → Customise → on.\n"
        "• Off: the 🎤 and the shortcut say the card is not set up; nothing is heard or "
        "graded.",
        "Voice Answer có nghe trên các thẻ này hay không.\n"
        "• Để chỉ trả lời một thẻ của note type bằng giọng nói: Note type / thẻ → note type "
        "đó → tắt mục này; rồi thẻ của nó (ví dụ mean2word) → Tùy chỉnh → bật.\n"
        "• Tắt: nút 🎤 và phím tắt báo thẻ chưa được thiết lập; không nghe và không chấm gì.",
    ),
)
ANSWER_FIELDS = Field(
    "",
    per_note_type=True,
    title=Text("Model answer fields", "Field đáp án mẫu"),
    renders_as="note_fields",
    blank_label=Text("Detect from the card", "Tự nhận ra từ thẻ"),
    section=sections.MATCHING,
    description=Text(
        "The fields holding the model answer, in order; their text is joined.\n"
        "• Detect from the card: on a cloze card, the hidden text; otherwise the first field "
        "the back of the card shows that its front does not (Back on a Basic card).\n"
        "• Example: Back, Say compares what you say with the Back field, then Say.",
        "Các field chứa đáp án mẫu, theo thứ tự; nội dung của chúng được nối lại.\n"
        "• Tự nhận ra từ thẻ: ở thẻ cloze là phần chữ bị che; ở thẻ khác là field đầu tiên mà "
        "mặt sau hiện còn mặt trước thì không (Back ở thẻ Basic).\n"
        "• Ví dụ: Back, Say so lời bạn nói với field Back, rồi Say.",
    ),
)
KEY_PHRASES_FIELD = Field(
    DEFAULT_KEY_PHRASES_FIELD,
    per_note_type=True,
    title=Text("Key phrases field", "Field cụm từ khóa"),
    renders_as="note_field",
    blank_label=_NO_FIELD,
    section=sections.KEY_PHRASES,
    description=Text(
        "The field listing the phrases a good answer uses (|| or one per line), which a "
        "spoken answer is graded on; any field, such as Word.\n"
        "• Example: “pay off || in the long run”; you say “it will pay off”: 1 of 2.\n"
        "• A field spelt another way still counts (KeyPhrases finds “Key Phrases”). "
        "(none): what you say is shown, never graded.",
        "Field liệt kê các cụm từ của một câu trả lời tốt (|| hoặc mỗi dòng một cụm), dùng "
        "để chấm câu trả lời nói; field nào cũng được, như Word.\n"
        "• Ví dụ: “pay off || in the long run”; bạn nói “it will pay off”: 1 trên 2.\n"
        "• Field viết kiểu khác vẫn được tính (KeyPhrases tìm thấy “Key Phrases”). (không "
        "có): chỉ hiện những gì bạn nói, không bao giờ chấm.",
    ),
)
STEM = Field(
    True,
    per_note_type=True,
    title=Text("Reduce words to their stem", "Đưa về từ gốc"),
    section=sections.KEY_PHRASES,
    description=Text(
        "On: word forms match (invest / invested / investing). Off: only the word itself "
        "counts, so “resilience” does not cover “resilient” (English answers).",
        "Bật: các dạng của từ đều khớp (invest / invested / investing). Tắt: chỉ đúng từ đó "
        "mới được tính, nên “resilience” không khớp “resilient” (câu trả lời tiếng Anh).",
    ),
)
GRADES = Field(
    True,
    per_note_type=True,
    title=Text("Voice Answer grades these cards", "Voice Answer chấm các thẻ này"),
    section=sections.GRADING,
    requires="grade_from_coverage",
    description=Text(
        "Off: Voice Answer still listens, fills the box and shows its check, but sets no "
        "grade for these cards; another grader or your press decides.\n"
        "• Example: a typing card where Answer Grading should grade the spelling alone.",
        "Tắt: Voice Answer vẫn nghe, điền ô đáp án và hiện phần kiểm tra, nhưng không chấm "
        "các thẻ này; bộ chấm khác hoặc nút bạn nhấn quyết định.\n"
        "• Ví dụ: thẻ gõ đáp án mà chỉ Answer Grading chấm chính tả.",
    ),
)
SUBMIT_AFTER_TRANSCRIBING = Field(
    True,
    per_note_type=True,
    title=after_transcribing.SHOW_TITLE,
    section=sections.AFTER,
    description=after_transcribing.SHOW_HELP,
)
ON_SILENCE = Field(
    after_transcribing.SHOW,
    per_note_type=True,
    title=after_transcribing.SILENCE_TITLE,
    choices=after_transcribing.SILENCE_CHOICES,
    choice_labels=after_transcribing.SILENCE_LABELS,
    section=sections.AFTER,
    requires="submit_after_transcribing",
    description=after_transcribing.SILENCE_HELP,
)
