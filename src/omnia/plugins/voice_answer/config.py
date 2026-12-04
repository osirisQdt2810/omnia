"""Voice Answer settings (the plugin's own Pydantic v1 model, rendered by the generic form).

Synced like every feature section, so nothing here is a credential: provider keys and
addresses live in ``[stt.*]`` of ``providers.toml``. Which engine and which model size answer
a recording are chosen under AI settings → Per feature (ADR-034); ``speech_provider`` and
``local_model`` stay here only for older builds, and are read as that choice's first value.
Choice-like fields are ``str`` with ``choices`` rather than ``Literal``, so a value saved by a
newer build still loads (ADR-010).
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Optional

from pydantic import Field, ValidationError

from omnia.core.config.base import PersistedModel
from omnia.core.i18n import Text
from omnia.core.labels import AI_SETTINGS_WINDOW, LEGACY_FIELD_NOTE
from omnia.core.providers.stt import LOCAL_STT_MODELS, available_stt_providers
from omnia.core.providers.tts import LANGUAGES
from omnia.core.reviewer.bottom_bar import BAR_PLACEMENTS, BOTTOM_BAR
from omnia.plugins.voice_answer.domain.answer import AnswerFields, parse_field_list

#: "" first: the default, meaning "this computer's own [stt] setting".
SPEECH_PROVIDERS = ("", *available_stt_providers())

#: The languages an answer can be in, by code; "" first: let the model detect it. Borrowed
#: from the TTS voice list (codes and names Omnia already translates): the speech-to-text
#: engines take the same two-letter codes. A code that list drops is still kept and shown,
#: because ``language`` stays a plain ``str``.
ANSWER_LANGUAGES = ("", *(language["code"] for language in LANGUAGES))
_LANGUAGE_LABELS = {
    "": Text("Detect automatically", "Tự nhận ra"),
    **{language["code"]: language["label"] for language in LANGUAGES},
}

# The headings the settings panel groups the fields under, in order.
_RECORDING = Text("Recording", "Ghi âm")
_MODEL_ANSWER = Text("Model answer", "Đáp án mẫu")
_CHECKING = Text("Checking", "Kiểm tra")
_GRADING = Text("Grading", "Chấm điểm")


#: What an empty field choice means inside a note type's entry: no field at all.
_NO_FIELD = Text("(none)", "(không có)")


class NoteTypeFields(PersistedModel):
    """One note type's entry in :attr:`VoiceAnswerSettings.note_types`: where its answer is.

    Its defaults are what an entry has always read as when it leaves a key out. The values are
    ``str`` (the answer fields comma-joined), so an older build, whose entry model is this one
    with plain ``str`` fields, reads every entry written now (ADR-010).
    """

    answer_fields: str = Field(
        "Back, Say",
        title=Text("Model answer fields", "Field đáp án mẫu"),
        renders_as="note_fields",
        blank_label=_NO_FIELD,
        description=Text(
            "The fields holding the model answer, in order; their text is joined.",
            "Các field chứa đáp án mẫu, theo thứ tự; nội dung của chúng được nối lại.",
        ),
    )
    key_phrases_field: str = Field(
        "KeyPhrases",
        title=Text("Key phrases field", "Field cụm từ khóa"),
        renders_as="note_field",
        blank_label=_NO_FIELD,
        description=Text(
            "The field listing the phrases a good answer uses, separated by || or one per "
            "line. (none): compare with the model answer's words only.",
            "Field liệt kê các cụm từ mà một câu trả lời tốt sẽ dùng, cách nhau bằng || hoặc "
            "mỗi dòng một cụm. (không có): chỉ so với các từ trong đáp án mẫu.",
        ),
    )

    @classmethod
    def entry(cls, value: Any) -> Optional[NoteTypeFields]:
        """``value`` read as an entry, or None when it is not one (then the note type has none).

        Lenient on purpose: one entry another build wrote in a shape this one cannot read must
        not take the whole section down with it (which would switch Voice Answer off).
        """
        if not isinstance(value, Mapping):
            return None
        try:
            return cls.parse_obj(value)
        except ValidationError:
            return None


class VoiceAnswerSettings(PersistedModel):
    """Settings for answering a card by voice."""

    shortcut: str = Field(
        "Ctrl+Shift+R",
        title=Text("Record shortcut", "Phím ghi âm"),
        section=_RECORDING,
        renders_as="shortcut",
        description=Text(
            "Press once to start recording, again to stop and transcribe (reviewer only).\n"
            "• To change it, press Change…, then the keys, e.g. Ctrl+Shift+R or F9.\n"
            "• One that Anki or another add-on already uses is not bound; you are told why.",
            "Nhấn một lần để bắt đầu ghi âm, nhấn lại để dừng và chép lời (chỉ trong màn hình "
            "ôn).\n"
            "• Muốn đổi, nhấn Đổi…, rồi nhấn tổ hợp phím, ví dụ Ctrl+Shift+R hoặc F9.\n"
            "• Phím mà Anki hoặc add-on khác đã dùng sẽ không được gán; bạn sẽ được báo lý do.",
        ),
    )
    # A plain ``str`` with ``choices`` (ADR-010): a code this list does not offer — one a newer
    # build added, or typed by hand before the dropdown — is kept and shown as itself.
    language: str = Field(
        "en",
        title=Text("Language", "Ngôn ngữ"),
        choices=ANSWER_LANGUAGES,
        choice_labels=_LANGUAGE_LABELS,
        section=_RECORDING,
        description=Text(
            "The language you answer in.\n"
            "• Detect automatically: the model works it out (slower, and short answers are "
            "guessed wrong).",
            "Ngôn ngữ bạn dùng để trả lời.\n"
            "• Tự nhận ra: model tự đoán ngôn ngữ (chậm hơn, và câu trả lời ngắn dễ bị đoán "
            "sai).",
        ),
    )
    # The two settings below are kept for older builds and read as Voice Answer's first
    # speech-to-text choice (ADR-024/034); the form no longer offers them.
    speech_provider: str = Field(
        "",
        title=Text("Speech recognition", "Nhận dạng giọng nói"),
        choices=SPEECH_PROVIDERS,
        description=LEGACY_FIELD_NOTE,
    )
    local_model: str = Field(
        "",
        title=Text("Local model", "Model trên máy"),
        choices=("", *LOCAL_STT_MODELS),
        description=LEGACY_FIELD_NOTE,
    )
    submit_after_transcribing: bool = Field(
        True,
        title=Text(
            "Show the answer after transcribing", "Hiện đáp án sau khi chép lời"
        ),
        section=_RECORDING,
        description=Text(
            "On a typing card, your words go into the answer box and the card flips, so "
            "Typing Accuracy grades it exactly as if you had typed. On a speaking card, the "
            "card flips to show what you said next to the model answer.\n"
            "• Off: the transcript waits; press Enter (or Show Answer) yourself.",
            "Ở thẻ gõ đáp án, lời bạn được điền vào ô đáp án và thẻ được lật, nên Typing "
            "Accuracy chấm nó đúng như khi bạn gõ. Ở thẻ nói, thẻ lật để hiện những gì bạn đã "
            "nói cạnh đáp án mẫu.\n"
            "• Tắt: bản chép lời chờ sẵn; bạn tự nhấn Enter (hoặc Show Answer).",
        ),
    )
    show_button: bool = Field(
        True,
        title=Text("Show the 🎤 button", "Hiện nút 🎤"),
        section=_RECORDING,
        description=Text(
            "A microphone button, where Position puts it. The shortcut works either way.",
            "Một nút micro, ở chỗ mà Vị trí chọn. Dù bật hay tắt, phím tắt vẫn dùng được.",
        ),
    )
    # A plain ``str`` with ``choices`` (ADR-010): a place added by a newer build must not make
    # this one refuse the section; an unknown value reads as the bottom bar (ADR-024).
    position: str = Field(
        BOTTOM_BAR,
        title=Text("Position", "Vị trí"),
        choices=BAR_PLACEMENTS.values,
        choice_labels=BAR_PLACEMENTS.labels,
        section=_RECORDING,
        requires="show_button",
        description=Text(
            "Where the 🎤 button sits.\n"
            "• Bottom bar, after Edit (default): in Anki's bottom bar, right after the Edit "
            "button; hovering it shows the shortcut above the bar.\n"
            "• Or a corner of the card area: top right, top left, bottom right or bottom "
            "left.",
            "Nút 🎤 nằm ở đâu.\n"
            "• Thanh dưới cùng, sau nút Edit (mặc định): trong thanh dưới cùng của Anki, ngay "
            "sau nút Edit; rê chuột lên nút để xem phím tắt phía trên thanh.\n"
            "• Hoặc một góc của vùng thẻ: trên bên phải, trên bên trái, dưới bên phải hoặc "
            "dưới bên trái.",
        ),
    )
    answer_fields: str = Field(
        "Back, Say",
        title=Text("Model answer fields", "Field đáp án mẫu"),
        section=_MODEL_ANSWER,
        description=Text(
            "On cards without a typing box: the fields holding the model answer, comma "
            "separated. Fields a note does not have are skipped.",
            "Ở thẻ không có ô gõ: các field chứa đáp án mẫu, cách nhau bằng dấu phẩy. Field "
            "nào note không có thì được bỏ qua.",
        ),
    )
    key_phrases_field: str = Field(
        "KeyPhrases",
        title=Text("Key phrases field", "Field cụm từ khóa"),
        section=_MODEL_ANSWER,
        description=Text(
            "The field listing the phrases a good answer uses, separated by || or one per "
            "line. Empty: compare with the model answer's words only.",
            "Field liệt kê các cụm từ mà một câu trả lời tốt sẽ dùng, cách nhau bằng || hoặc "
            "mỗi dòng một cụm. Để trống: chỉ so với các từ trong đáp án mẫu.",
        ),
    )
    # The entries stay raw tables (``Any``, not the entry model): one entry another build wrote
    # in a shape this one cannot read is skipped where it is used, never a reason to refuse the
    # section (ADR-010). Each is read through ``NoteTypeFields.entry``.
    note_types: dict[str, Any] = Field(
        default_factory=dict,
        title=Text("Note types", "Note type"),
        section=_MODEL_ANSWER,
        renders_as="note_type_map",
        entry_model=NoteTypeFields,
        description=Text(
            "A note type that names its fields differently gets its own fields here. Every "
            "note type not in this list uses the two settings above.",
            "Note type nào đặt tên field khác thì chọn field riêng cho nó ở đây. Mọi note "
            "type không có trong danh sách này dùng hai cài đặt ở trên.",
        ),
    )

    phrase_threshold: float = Field(
        0.6,
        ge=0.3,
        le=1.0,
        title=Text("Phrase match", "Khớp cụm từ"),
        section=_CHECKING,
        description=Text(
            "How much of a key phrase you must say for it to count (0.6: two words of "
            "three). Word forms match: invest / invested / investing.",
            "Bạn phải nói được bao nhiêu phần của một cụm từ khóa thì nó mới được tính (0.6: "
            "hai trên ba từ). Các dạng của từ vẫn khớp: invest / invested / investing.",
        ),
    )
    semantic_check: bool = Field(
        False,
        title=Text(
            "Also check meaning (local model)", "Kiểm tra cả nghĩa (model trên máy)"
        ),
        section=_CHECKING,
        description=Text(
            "Counts paraphrases: “over time” for “in the long run”, and shows how close your "
            "answer's meaning is to the model answer.\n"
            "• Needs the faster_whisper runtime; downloads a ~90 MB model once. Offline.",
            "Tính cả cách nói khác: “over time” cho “in the long run”, và cho thấy nghĩa câu "
            "trả lời của bạn gần với đáp án mẫu tới đâu.\n"
            "• Cần runtime faster_whisper; tải về một model ~90 MB một lần. Không cần mạng.",
        ),
    )
    semantic_threshold: float = Field(
        0.6,
        ge=0.3,
        le=0.95,
        # A twentieth: the tenths grid stops at 0.9 and never reaches the top of the scale.
        step=0.05,
        title=Text("Meaning match", "Khớp nghĩa"),
        section=_CHECKING,
        requires="semantic_check",
        description=Text(
            "How close in meaning a missed phrase must be to count as paraphrased.",
            "Một cụm bị sót phải gần nghĩa tới mức nào thì được tính là đã nói theo cách khác.",
        ),
    )
    llm_feedback: bool = Field(
        False,
        title=Text("Ask the AI for feedback", "Nhờ AI nhận xét"),
        section=_CHECKING,
        description=Text(
            "Sends your transcript and the model answer to Voice Answer's text model, chosen "
            "in {window} → Per feature (Omnia's default until you pick one), and shows the "
            "points you covered, the ones you missed, and one tip.\n"
            "• Costs one request per answer; never changes the grade.",
            "Gửi bản chép lời và đáp án mẫu tới model văn bản của Voice Answer, chọn trong "
            "{window} → Theo tính năng (mặc định của Omnia cho tới khi bạn chọn), rồi hiện các "
            "ý bạn đã nói tới, các ý còn thiếu và một mẹo.\n"
            "• Tốn một request cho mỗi câu trả lời; không bao giờ đổi điểm.",
        ).format(window=AI_SETTINGS_WINDOW),
    )
    grade_from_coverage: bool = Field(
        False,
        title=Text(
            "Grade speaking cards from coverage", "Chấm thẻ nói theo độ bao phủ"
        ),
        section=_GRADING,
        description=Text(
            "On cards without a typing box, grade from the share of key phrases you said "
            "instead of the button you press: at or above the Good mark → Good, at or above "
            "the Hard mark → Hard, below → Again. Never Easy.\n"
            "• Off: what you said is only shown; your own press grades the card.",
            "Ở thẻ không có ô gõ, chấm theo tỉ lệ cụm từ khóa bạn đã nói thay cho nút bạn "
            "nhấn: từ mốc Good trở lên → Good, từ mốc Hard trở lên → Hard, thấp hơn → Again. "
            "Không bao giờ là Easy.\n"
            "• Tắt: những gì bạn nói chỉ được hiển thị; nút bạn tự nhấn chấm điểm thẻ.",
        ),
    )
    good_from: float = Field(
        0.8,
        ge=0.0,
        le=1.0,
        title=Text("Good from", "Good từ"),
        section=_GRADING,
        requires="grade_from_coverage",
        description=Text(
            "Coverage at or above this is graded Good.",
            "Độ bao phủ từ mức này trở lên được chấm Good.",
        ),
    )
    hard_from: float = Field(
        0.5,
        ge=0.0,
        le=1.0,
        title=Text("Hard from", "Hard từ"),
        section=_GRADING,
        requires="grade_from_coverage",
        description=Text(
            "Coverage at or above this (and below Good) is graded Hard; below is Again.",
            "Độ bao phủ từ mức này trở lên (và dưới Good) được chấm Hard; thấp hơn là Again.",
        ),
    )

    def fields_for(self, note_type: str) -> AnswerFields:
        """The answer/key-phrase field names to read on a note of ``note_type``."""
        override = NoteTypeFields.entry(self.note_types.get(note_type))
        source = override if override is not None else self
        return AnswerFields(
            answer=parse_field_list(
                getattr(source, "answer_fields", self.answer_fields)
            ),
            key_phrases=str(
                getattr(source, "key_phrases_field", self.key_phrases_field)
            ).strip(),
        )
