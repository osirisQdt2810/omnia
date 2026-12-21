"""The settings of what a card is answered with: its fields, its words, what it does (pure).

Each field here is assigned to its key in Voice Answer's settings model, beside every other
setting a note type or one card of it may have its own of (``per_note_type=True``, through the
shared Note types / cards button; ADR-090, ADR-098), in the group of the flow it acts in
(:mod:`.sections`). The global value is what every card reads until its note type, or the card
itself, is customised there; the two field settings have none (``scoped_only``): only a note
type or card names its own fields, and blank detects them from the card.

- Whether Voice Answer listens on the card at all (``answer_by_voice``, Listening): off on a
  note type and on for one of its cards answers that card only.
- Stemming (Word match), its model answer fields (Answer matching) and its key phrases field
  (Key phrase matching).
- What the card does once an answer is written down (After answering,
  :mod:`~omnia.plugins.reviewing.voice_answer.cards.after_transcribing`).

Also the choice tables the settings share: the answer languages and the recording modes.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from pydantic import Field

from omnia.core.intelligence.providers.tts import LANGUAGES
from omnia.core.language.i18n import Help, Text
from omnia.plugins.reviewing.voice_answer.cards import after_transcribing, sections
from omnia.plugins.reviewing.voice_answer.matching.answer_source import (
    AUTO,
    MANUAL,
    NO_KEY_PHRASES,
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
#: What an empty field choice means: worked out from the card.
_DETECT = Text("Detect from the card", "Tự nhận ra từ thẻ")
#: A row that acts only on cards with key phrases: hidden on the page of a note type (or card)
#: whose Key phrases field is "None".
WITH_KEY_PHRASES = f"key_phrases_field!={NO_KEY_PHRASES}"
#: What such a row says on Voice Answer's own page, where no note type is chosen.
ONLY_WITH_KEY_PHRASES = Text(
    "Only for note types with key phrases", "Chỉ cho note type có cụm từ khóa"
)

ANSWER_BY_VOICE = Field(
    True,
    per_note_type=True,
    title=Text("Answer by voice", "Trả lời bằng giọng nói"),
    section=sections.LISTENING,
    description=Help(
        what=Text(
            "Whether Voice Answer listens on these cards.",
            "Voice Answer có nghe trên các thẻ này hay không.",
        ),
        why=Text(
            "Answer only the cards you want to say aloud by voice.",
            "Chỉ trả lời bằng giọng nói những thẻ bạn muốn nói ra.",
        ),
        example=Text(
            "To answer only one card of a note type by voice: Note types / cards → "
            "the note type → turn this off; then its card (for example mean2word) → "
            "Customise → switch it on.",
            "Để chỉ trả lời một thẻ của note type bằng giọng nói: Note type / thẻ → "
            "note type đó → tắt mục này; rồi thẻ của nó (ví dụ mean2word) → Tùy chỉnh "
            "→ bật mục này.",
        ),
        watch_out=Text(
            "Off: the 🎤 and the shortcut say the card is not set up; nothing is heard "
            "or graded.",
            "Tắt: nút 🎤 và phím tắt báo thẻ chưa được thiết lập; không nghe và không "
            "chấm gì.",
        ),
    ),
)
ANSWER_FIELDS = Field(
    "",
    per_note_type=True,
    scoped_only=True,
    title=Text("Model answer fields", "Field đáp án mẫu"),
    renders_as="note_fields",
    blank_label=_DETECT,
    section=sections.ANSWER,
    description=Help(
        what=Text(
            "The fields of this note type holding the model answer, in order; their "
            "text is joined.",
            "Các field của note type này chứa đáp án mẫu, theo thứ tự; nội dung của "
            "chúng được nối lại.",
        ),
        why=Text(
            "What you say is compared with this text.",
            "Lời bạn nói được so với nội dung này.",
        ),
        example=Text(
            "Back, Say compares what you say with the Back field, then Say.",
            "Back, Say so lời bạn nói với field Back, rồi Say.",
        ),
        details=(
            Text(
                "Detect from the card: on a cloze card, the hidden text; otherwise "
                "the first field the back of the card shows that its front does not "
                "(Back on a Basic card).",
                "Tự nhận ra từ thẻ: ở thẻ cloze là phần chữ bị che; ở thẻ khác là "
                "field đầu tiên mà mặt sau hiện còn mặt trước thì không (Back ở thẻ "
                "Basic).",
            ),
            Text(
                "Chosen per note type or card under Note types / cards.",
                "Chọn cho từng note type hoặc thẻ ở Note type / thẻ.",
            ),
        ),
    ),
)
KEY_PHRASES_FIELD = Field(
    "",
    per_note_type=True,
    scoped_only=True,
    title=Text("Key phrases field", "Field cụm từ khóa"),
    renders_as="note_field",
    blank_label=_DETECT,
    # A fixed option before the note type's fields: no key phrases at all.
    choice_labels={NO_KEY_PHRASES: Text("None", "Không")},
    section=sections.ANSWER,
    description=Help(
        what=Text(
            "The field of this note type listing the phrases a good answer uses (|| "
            "or one per line); any field, such as Word.",
            "Field của note type này liệt kê các cụm từ của một câu trả lời tốt (|| "
            "hoặc mỗi dòng một cụm); field nào cũng được, như Word.",
        ),
        why=Text(
            "A spoken answer is graded on these phrases.",
            "Câu trả lời nói được chấm theo các cụm từ này.",
        ),
        example=Text(
            "“pay off || in the long run”; you say “it will pay off”: 1 of 2.",
            "“pay off || in the long run”; bạn nói “it will pay off”: 1 trên 2.",
        ),
        details=(
            Text(
                "Detect from the card: a field named like Key phrases (“KeyPhrases”, "
                "“Key Phrases”), else none: what you say is shown, graded only as a "
                "short answer.",
                "Tự nhận ra từ thẻ: field có tên như Key phrases (“KeyPhrases”, “Key "
                "Phrases”), nếu không có thì không dùng: lời bạn nói được hiển thị, "
                "chỉ chấm như đáp án ngắn.",
            ),
            Text(
                "Optional. None: the note type has no key phrases, and the rows that "
                "only act on them are hidden on its page.",
                "Không bắt buộc. Không: note type không có cụm từ khóa, và các dòng chỉ "
                "dùng cho chúng bị ẩn ở trang của nó.",
            ),
            Text(
                "Chosen per note type or card under Note types / cards.",
                "Chọn cho từng note type hoặc thẻ ở Note type / thẻ.",
            ),
        ),
    ),
)
STEM = Field(
    True,
    per_note_type=True,
    title=Text("Reduce words to their stem", "Đưa về từ gốc"),
    section=sections.ANSWER_MATCH,
    description=Help(
        what=Text(
            "On: word forms match (invest / invested / investing), in both matchings "
            "below.",
            "Bật: các dạng của từ đều khớp (invest / invested / investing), ở cả hai "
            "cách so bên dưới.",
        ),
        why=Text(
            "A spoken answer in another form of the word still counts.",
            "Câu trả lời nói ở dạng khác của từ vẫn được tính.",
        ),
        watch_out=Text(
            "Off: only the word itself counts, so “resilience” does not cover "
            "“resilient” (English answers).",
            "Tắt: chỉ đúng từ đó mới được tính, nên “resilience” không khớp "
            "“resilient” (câu trả lời tiếng Anh).",
        ),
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
