"""The settings of what a card is answered with: its fields, its words, what it does (pure).

Each field here is assigned to its key in Voice Answer's settings model, beside every other
setting a note type or one card of it may have its own of (``per_note_type=True``, through the
shared Note types / cards button; ADR-090, ADR-098), in the group of the flow it acts in
(:mod:`.sections`). The global value is what every card reads until its note type, or the card
itself, is customised there; the two field settings have none (``scoped_only``): only a note
type or card names its own fields, and blank detects them from the card.

- Its model answer fields and its key phrases field (The card's answer), and stemming (Answer
  match, under Grading).
- What the card does once an answer is written down (After answering,
  :mod:`~omnia.plugins.reviewing.voice_answer.cards.after_transcribing`), and whether the AI
  is asked for feedback on it (:data:`LLM_FEEDBACK`).

Also the choice tables the settings share: the answer languages and the recording modes.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

from collections.abc import Sequence

from pydantic import Field

from omnia.core.components.config.note_types import OverrideEntry
from omnia.core.intelligence.providers.tts import LANGUAGES
from omnia.core.language.i18n import Help, Text
from omnia.plugins.reviewing.voice_answer.cards import after_transcribing, sections
from omnia.plugins.reviewing.voice_answer.matching.answer_source import (
    AUTO,
    MANUAL,
    NO_KEY_PHRASES,
)

#: What the Assistant is told of a note type's or a card's own settings: picked, never typed.
_DESCRIBED = (
    "answer_fields",
    "key_phrases_field",
    "stem",
    "language",
    "mode",
    "hint_strength",
    "grade_from_coverage",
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
            "With key phrases, each one is lined up with what you said (Share of a key phrase "
            "to say), beside the Answer match of a short answer: the answer is right when "
            "either is, and the higher score counts. Used for: verdict and grade.",
            "Có cụm từ khóa thì từng cụm được xếp thẳng hàng với lời bạn nói (Phần cụm từ khóa "
            "cần nói), bên cạnh Khớp đáp án của đáp án ngắn: câu trả lời đúng khi một trong "
            "hai đúng, và điểm cao hơn được tính. Dùng cho: kết quả đúng/sai và điểm.",
        ),
        example=Text(
            "“pay off || in the long run”; you say “it will pay off”: 1 of 2.",
            "“pay off || in the long run”; bạn nói “it will pay off”: 1 trên 2.",
        ),
        details=(
            Text(
                "Detect from the card: a field named like Key phrases (“KeyPhrases”, "
                "“Key Phrases”), else none: a short answer is judged by its Answer match "
                "alone, a long one lined up whole.",
                "Tự nhận ra từ thẻ: field có tên như Key phrases (“KeyPhrases”, “Key "
                "Phrases”), nếu không có thì không dùng: đáp án ngắn chỉ được chấm bằng Khớp "
                "đáp án, đáp án dài được xếp thẳng hàng cả câu.",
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
LLM_FEEDBACK = Field(
    False,
    per_note_type=True,
    title=Text("Ask the AI for feedback", "Nhờ AI nhận xét"),
    section=sections.AFTER,
    description=Help(
        what=Text(
            "After each answer, the AI lists the points you covered, the ones you "
            "missed, and one tip.",
            "Sau mỗi câu trả lời, AI liệt kê các ý bạn đã nói tới, các ý còn "
            "thiếu và một mẹo.",
        ),
        why=Text(
            "Learn what a fuller answer would have said.",
            "Biết một câu trả lời đầy đủ hơn sẽ nói gì.",
        ),
        details=Text(
            "Your transcript and the model answer go to Voice Answer's text "
            "model, chosen just below once this is on (Omnia's default until you "
            "pick one).",
            "Bản chép lời và đáp án mẫu được gửi tới model văn bản của Voice "
            "Answer, chọn ngay bên dưới khi mục này được bật (mặc định của Omnia "
            "cho tới khi bạn chọn).",
        ),
        watch_out=Text(
            "Costs one request per answer; never changes the grade.",
            "Tốn một request cho mỗi câu trả lời; không bao giờ đổi điểm.",
        ),
    ),
)


class OwnSettings:
    """What a note type and its cards have of their own, in words for the Assistant."""

    @staticmethod
    def described(scopes: Sequence[OverrideEntry]) -> str:
        """The picked values (fields, switches, the language) of each stored scope."""
        parts = []
        for scope in scopes:
            values = ", ".join(
                f"{key}={str(scope.values[key])[:60]}"
                for key in _DESCRIBED
                if key in scope.values
            )
            where = f"card {scope.card}" if scope.card else "the note type"
            where += " (off)" if scope.enabled is False else ""
            parts.append(f"{where}: {values}" if values else where)
        return "its own settings for " + "; ".join(parts)
