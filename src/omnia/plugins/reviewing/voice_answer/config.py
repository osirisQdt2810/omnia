"""Voice Answer settings (the plugin's own Pydantic v1 model, rendered by the generic form).

Synced like every feature section, so nothing here is a credential: provider keys and
addresses live in ``[stt.*]`` of ``providers.toml``. Which engine and which model size answer
a recording are chosen in its "Speech model" row (ADR-034); ``speech_provider`` and
``local_model`` stay here only for older builds, and are read as that choice's first value.
Choice-like fields are ``str`` with ``choices`` rather than ``Literal``, so a value saved by a
newer build still loads (ADR-010).

Which fields a card's answer is read from is set per note type and card (``note_types``,
ADR-095), else worked out from the card (``matching.answer_source``). The global
``answer_fields`` and ``key_phrases_field`` left the form; a section that stores them is still
read, for the note types that have no entry of their own.
"""

from __future__ import annotations

from typing import Any

from pydantic import Field, root_validator

from omnia.core.components.config.base import PersistedModel
from omnia.core.components.config.fields import Band, Bands
from omnia.core.intelligence.providers.stt import available_stt_providers
from omnia.core.intelligence.providers.tts import LANGUAGES
from omnia.core.intelligence.speech.listening.endpointing import (
    HIGH,
    LOW,
    MEDIUM,
    SENSITIVITIES,
)
from omnia.core.language.i18n import LEGACY_FIELD_NOTE, Text
from omnia.core.reviewer.bottom_bar import BAR_PLACEMENTS, BOTTOM_BAR
from omnia.plugins.reviewing.voice_answer.matching.answer_source import (
    AUTO,
    MANUAL,
    MODES,
)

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
#: A note type's own language: blank is the default language, set below the note types.
_DEFAULT_LANGUAGE = Text("Default language", "Ngôn ngữ mặc định")
_ENTRY_LANGUAGE_LABELS = {**_LANGUAGE_LABELS, "": _DEFAULT_LANGUAGE}

# The headings the settings panel groups the fields under, in order.
_RECORDING = Text("Recording", "Ghi âm")
_NOTE_TYPES = Text("Note types", "Note type")
_CHECKING = Text("Checking", "Kiểm tra")
_GRADING = Text("Grading", "Chấm điểm")

_MODE_LABELS = {
    MANUAL: Text("Manual", "Thủ công"),
    AUTO: Text("Auto (hands-free)", "Tự động (rảnh tay)"),
}
#: The hands-free settings act only in Auto mode (``requires`` on that choice).
_IN_AUTO = f"mode={AUTO}"
_SECONDS = Text("s", "giây")

# Coverage's three cutoffs and the four bands between them, drawn as ONE track. Every band is
# fixed (no key): unlike Answer Grading's, none can be switched to "No", so each always grades.
# The tones follow Anki's answer buttons: Again red, Hard amber, Good green, Easy blue.
_BANDS = Bands(
    title=Text("Grade bands", "Các dải điểm"),
    cutoffs=("hard_from", "good_from", "easy_from"),
    bands=(
        Band("", "Again", tone="danger"),
        Band("", "Hard", tone="warning"),
        Band("", "Good", tone="success"),
        Band("", "Easy", tone="info"),
    ),
    # Nothing on this track switches off, so there is no "off" word to show.
    off_label="",
)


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
        choice_labels={"": Text("As set above", "Như ở trên"), **_MODE_LABELS},
        description=Text(
            "Whether this card listens hands-free. As set above: the Mode under Recording.",
            "Thẻ này có tự nghe (rảnh tay) hay không. Như ở trên: theo Chế độ trong phần Ghi "
            "âm.",
        ),
    )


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
    # New keys only (ADR-010): an older build ignores them and records as it always did. A
    # plain ``str`` with ``choices``; an unknown mode reads as Manual.
    mode: str = Field(
        MANUAL,
        title=Text("Mode", "Chế độ"),
        choices=MODES,
        choice_labels=_MODE_LABELS,
        choice_help={
            MANUAL: Text(
                "Press to start, press again to stop",
                "Nhấn để bắt đầu, nhấn lần nữa để dừng",
            ),
            AUTO: Text(
                "Listens when a question appears and stops when you pause",
                "Tự nghe khi câu hỏi hiện ra và dừng khi bạn ngừng nói",
            ),
        },
        section=_RECORDING,
        description=Text(
            "How a recording starts and stops.\n"
            "• Auto waits for the card's own audio to end, listens, and ends your answer after "
            "a pause. Saying nothing in time is an empty answer.\n"
            "• Use headphones, so the microphone does not hear the card.",
            "Bản ghi âm bắt đầu và dừng thế nào.\n"
            "• Tự động chờ audio của thẻ phát xong, lắng nghe, rồi kết thúc câu trả lời khi "
            "bạn ngừng nói. Không nói gì kịp lúc là một câu trả lời trống.\n"
            "• Hãy dùng tai nghe để micro không nghe thấy tiếng của thẻ.",
        ),
    )
    start_timeout_seconds: float = Field(
        6.0,
        ge=2.0,
        le=30.0,
        title=Text("Wait for you to speak", "Chờ bạn bắt đầu nói"),
        unit=_SECONDS,
        section=_RECORDING,
        requires=_IN_AUTO,
        description=Text(
            "Say nothing for this long and the answer is empty: “No answer”.",
            "Không nói gì trong khoảng này thì câu trả lời là trống: “Không có câu trả lời”.",
        ),
    )
    end_silence_seconds: float = Field(
        1.2,
        ge=0.5,
        le=3.0,
        title=Text("End after a pause of", "Kết thúc sau khi ngừng nói"),
        unit=_SECONDS,
        section=_RECORDING,
        requires=_IN_AUTO,
        description=Text(
            "A shorter pause is hesitation and your answer goes on; a pause this long ends "
            "it. Raise it if you are cut off while you think.",
            "Ngừng ngắn hơn là đang ngập ngừng và câu trả lời vẫn tiếp tục; ngừng lâu bằng "
            "khoảng này thì kết thúc. Tăng lên nếu bạn bị ngắt khi đang nghĩ.",
        ),
    )
    # At most 30 s of waiting and 90 s of answer: a take stays within the two minutes a manual
    # recording is capped at (and so under the cloud transcription APIs' 25 MB upload limit).
    # Its clock backstop, for a stream that stalls, adds a 2 s grace (122 s at the most).
    max_duration_seconds: float = Field(
        60.0,
        ge=10.0,
        le=90.0,
        title=Text("Longest answer", "Câu trả lời dài nhất"),
        unit=_SECONDS,
        section=_RECORDING,
        requires=_IN_AUTO,
        description=Text(
            "From the moment you start speaking; then the answer is transcribed, pause or not.",
            "Tính từ lúc bạn bắt đầu nói; hết khoảng này câu trả lời được chép lời, dù bạn "
            "ngừng hay chưa.",
        ),
    )
    # A plain ``str`` with ``choices`` (ADR-010); an unknown value reads as medium.
    sensitivity: str = Field(
        MEDIUM,
        title=Text("Sensitivity", "Độ nhạy"),
        choices=SENSITIVITIES,
        choice_labels={
            LOW: Text("Low", "Thấp"),
            MEDIUM: Text("Medium", "Vừa"),
            HIGH: Text("High", "Cao"),
        },
        section=_RECORDING,
        requires=_IN_AUTO,
        description=Text(
            "How loud you must speak for your answer to start.\n"
            "• Low: a noisy room; only a clear voice counts.\n"
            "• High: a quiet voice in a quiet room.",
            "Bạn phải nói to tới mức nào thì câu trả lời mới bắt đầu.\n"
            "• Thấp: phòng ồn; chỉ giọng nói rõ mới được tính.\n"
            "• Cao: giọng nhỏ trong phòng yên tĩnh.",
        ),
    )
    # The two settings below are kept for older builds and read as Voice Answer's first
    # speech-to-text choice (ADR-024/034); the form no longer offers them.
    speech_provider: str = Field(
        "",
        title=Text("Speech", "Giọng nói"),
        choices=SPEECH_PROVIDERS,
        description=LEGACY_FIELD_NOTE,
    )
    local_model: str = Field(
        "",
        title=Text("Local model", "Model trên máy"),
        # No longer offered (its local engine moved into omnia-infer, §5.1): a value this
        # build's form shows nobody writes, but an older section's still parses (ADR-010).
        choices=(),
        description=LEGACY_FIELD_NOTE,
    )
    submit_after_transcribing: bool = Field(
        True,
        title=Text(
            "Show the answer after transcribing", "Hiện đáp án sau khi chép lời"
        ),
        section=_RECORDING,
        description=Text(
            "The card flips by itself once your words are written down. On a typing card "
            "they go into the answer box first, so Answer Grading grades them exactly as if "
            "you had typed; on a speaking card, what you said shows next to the model answer.\n"
            "• Off: the transcript waits; press Enter (or Show Answer) yourself.",
            "Thẻ tự lật khi lời bạn đã được chép xong. Ở thẻ gõ đáp án, lời bạn được điền vào ô "
            "đáp án trước, nên Answer Grading chấm đúng như khi bạn gõ; ở thẻ nói, những gì "
            "bạn đã nói hiện cạnh đáp án mẫu.\n"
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
    # The answer fields and key phrases field every note type shared before note types had
    # their own. Off the form; read only when the section stores them, for a note type with no
    # entry and one of these fields (ModelAnswerResolver), and never rewritten.
    answer_fields: str = "Back, Say"
    key_phrases_field: str = "KeyPhrases"
    # The entries stay raw tables (``Any``, not the entry model): one entry another build wrote
    # in a shape this one cannot read is no entry where it is used, never a reason to refuse
    # the section (ADR-010).
    note_types: dict[str, Any] = Field(
        default_factory=dict,
        title=Text("Fields per note type", "Field theo từng note type"),
        section=_NOTE_TYPES,
        renders_as="note_type_map",
        entry_model=NoteTypeFields,
        by_card=True,
        description=Text(
            "Which cards of a note type Voice Answer runs on, and for each its answer and key "
            "phrases. Click the note type's name to tick All cards or some cards; click a "
            "card to edit it. Cards not ticked are not answered by voice. A note type not in "
            "this list runs on every card, worked out from the card.",
            "Voice Answer chạy trên những thẻ nào của một note type, và với mỗi thẻ thì đáp "
            "án và cụm từ khóa của nó. Nhấn tên note type để tick Tất cả thẻ hoặc vài thẻ; "
            "nhấn một thẻ để sửa nó. Thẻ không được tick thì không trả lời bằng giọng nói. "
            "Note type không có trong danh sách này chạy trên mọi thẻ, tự nhận ra từ thẻ.",
        ),
    )
    # A plain ``str`` with ``choices`` (ADR-010): a code this list does not offer — one a newer
    # build added, or typed by hand before the dropdown — is kept and shown as itself.
    language: str = Field(
        "en",
        title=_DEFAULT_LANGUAGE,
        choices=ANSWER_LANGUAGES,
        choice_labels=_LANGUAGE_LABELS,
        section=_NOTE_TYPES,
        description=Text(
            "The language you answer in, on every note type that does not set its own.\n"
            "• Detect automatically: the model works it out (slower, and short answers are "
            "guessed wrong).",
            "Ngôn ngữ bạn dùng để trả lời, ở mọi note type không đặt ngôn ngữ riêng.\n"
            "• Tự nhận ra: model tự đoán ngôn ngữ (chậm hơn, và câu trả lời ngắn dễ bị đoán "
            "sai).",
        ),
    )

    phrase_threshold: float = Field(
        0.6,
        ge=0.3,
        le=1.0,
        title=Text("Phrase match", "Khớp cụm từ"),
        format="percent",
        section=_CHECKING,
        description=Text(
            "How much of a key phrase you must say for it to count (0.6: two words of "
            "three). Word forms match unless a card turns off Reduce words to their stem.",
            "Bạn phải nói được bao nhiêu phần của một cụm từ khóa thì nó mới được tính (0.6: "
            "hai trên ba từ). Các dạng của từ vẫn khớp, trừ khi thẻ tắt Đưa về từ gốc.",
        ),
    )
    semantic_check: bool = Field(
        False,
        title=Text("Also check meaning", "Kiểm tra cả nghĩa"),
        section=_CHECKING,
        description=Text(
            "Also counts a key phrase said in other words. For example “over time” for "
            "“in the long run”; it also shows how close your answer's meaning is to the model "
            "answer.\n"
            "• Uses Voice Answer's Sentence embedding model, chosen just below once this is on "
            "(Omnia's default until you pick one). It lists the models installed on your "
            "endpoints, such as omnia-infer on this computer.\n"
            "• MiniLM reads English only; a multilingual model reads every language.",
            "Tính cả cụm từ khóa được nói theo cách khác. Ví dụ “over time” cho “in the long "
            "run”; nó cũng cho thấy nghĩa câu trả lời của bạn gần với đáp án mẫu tới đâu.\n"
            "• Dùng model nhúng câu (sentence embedding) của Voice Answer, chọn ngay bên dưới "
            "khi mục này được bật (mặc định của Omnia cho tới khi bạn chọn). Danh sách gồm các "
            "model đã cài trên endpoint của bạn, như omnia-infer trên máy tính này.\n"
            "• MiniLM chỉ đọc tiếng Anh; model đa ngôn ngữ đọc được mọi ngôn ngữ.",
        ),
    )
    semantic_threshold: float = Field(
        0.6,
        ge=0.3,
        le=0.95,
        # A twentieth: the tenths grid stops at 0.9 and never reaches the top of the scale.
        step=0.05,
        title=Text("Meaning match", "Khớp nghĩa"),
        format="percent",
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
            "After each answer, the AI lists the points you covered, the ones you missed, and "
            "one tip. Your transcript and the model answer go to Voice Answer's text model, "
            "chosen just below once this is on (Omnia's default until you pick one).\n"
            "• Costs one request per answer; never changes the grade.",
            "Sau mỗi câu trả lời, AI liệt kê các ý bạn đã nói tới, các ý còn thiếu và một mẹo. "
            "Bản chép lời và đáp án mẫu được gửi tới model văn bản của Voice Answer, chọn ngay "
            "bên dưới khi mục này được bật (mặc định của Omnia cho tới khi bạn chọn).\n"
            "• Tốn một request cho mỗi câu trả lời; không bao giờ đổi điểm.",
        ),
    )
    # The model the Pronunciation check re-checks with: ONE choice in the shared two-source
    # control, stored as a provider id and a model id (ADR-010: new keys an older build
    # ignores). ``recheck_model`` came first, holding a builtin size or "" (the next size up);
    # an older build still reads it as a size. A section that stores no provider is translated
    # on read into an explicit builtin model (``feedback.recheck_choice.RecheckChoice``).
    recheck_provider: str = Field(
        "",
        title=Text("Re-check provider", "Nhà cung cấp kiểm tra lại"),
        section=_CHECKING,
    )
    # Where an endpoint runs the re-check model (``cpu`` / ``gpu``; "" not said), ADR-067. Shown
    # and kept with the choice; the panel's picker starts on it, and a re-check names it in its
    # request's ``X-Omnia-Mode`` header.
    recheck_mode: str = Field(
        "",
        title=Text("Re-check mode", "Chế độ kiểm tra lại"),
        section=_CHECKING,
    )
    recheck_model: str = Field(
        "",
        title=Text("Re-check with", "Kiểm tra lại bằng"),
        renders_as="model_source",
        model_kind="stt",
        provider_key="recheck_provider",
        mode_key="recheck_mode",
        section=_CHECKING,
        description=Text(
            "The model the Pronunciation check offers first to hear your answer again: a "
            "cloud service's, or one installed on one of your own endpoints (AI settings → "
            "🔑 Keys).",
            "Model mà phần Kiểm tra phát âm đề xuất trước để nghe lại câu trả lời của bạn: "
            "của một dịch vụ trên mạng, hoặc một model đã cài trên một endpoint của riêng bạn "
            "(Cài đặt AI → 🔑 Key).",
        ),
    )
    # A new key (ADR-010): an older build ignores it.
    check_shortcut: str = Field(
        "Ctrl+Shift+K",
        title=Text("Pronunciation check shortcut", "Phím kiểm tra phát âm"),
        section=_CHECKING,
        renders_as="shortcut",
        description=Text(
            "Opens or closes the Pronunciation check on the back of a card you answered by "
            "voice, as the 🗣 in Anki's bottom bar does (reviewer only).\n"
            "• One that Anki or another add-on already uses is not bound; you are told why.",
            "Mở hoặc đóng phần Kiểm tra phát âm ở mặt sau của thẻ bạn đã trả lời bằng giọng "
            "nói, như nút 🗣 ở thanh dưới cùng của Anki (chỉ trong màn hình ôn).\n"
            "• Phím mà Anki hoặc add-on khác đã dùng sẽ không được gán; bạn sẽ được báo lý do.",
        ),
    )
    # The key keeps its first name (ADR-010); only its words changed (ADR-095).
    grade_from_coverage: bool = Field(
        False,
        per_note_type=True,
        title=Text("Grade spoken answers", "Chấm câu trả lời nói"),
        section=_GRADING,
        description=Text(
            "On any card where an answer was heard, the share of its key phrases you said "
            "grades the card, not the button you press, by the Grade bands below.\n"
            "• On a typing-box or choice card, Answer Grading measures it too: the grader "
            "higher in Grading Status › Grading order decides.\n"
            "• Off: what you said is only shown; your own press grades the card.",
            "Ở mọi thẻ mà câu trả lời được nghe thấy, tỷ lệ cụm từ khóa bạn đã nói chấm điểm "
            "thẻ, không phải nút bạn nhấn, theo Các dải điểm bên dưới.\n"
            "• Ở thẻ có ô gõ hoặc ở choice, Answer Grading cũng đo nó: bộ chấm đứng cao hơn "
            "trong Grading Status › Thứ tự chấm quyết định.\n"
            "• Tắt: những gì bạn nói chỉ được hiển thị; nút bạn tự nhấn chấm điểm thẻ.",
        ),
    )
    # The three cutoffs and the four bands between them, drawn as ONE track (``_BANDS``,
    # declared on ``good_from``, its lead). ``hard_from`` and ``good_from`` keep the keys of
    # the two sliders they replace; ``easy_from`` is new (ADR-010: an older build ignores it).
    hard_from: float = Field(
        0.5,
        per_note_type=True,
        ge=0.0,
        le=1.0,
        title=Text("Hard from", "Hard từ"),
        format="percent",
        section=_GRADING,
        requires="grade_from_coverage",
        description=Text(
            "Coverage at or above this (and below Good) is graded Hard; below is Again.",
            "Độ bao phủ từ mức này trở lên (và dưới Good) được chấm Hard; thấp hơn là Again.",
        ),
    )
    good_from: float = Field(
        0.8,
        per_note_type=True,
        ge=0.0,
        le=1.0,
        title=Text("Good from", "Good từ"),
        format="percent",
        section=_GRADING,
        requires="grade_from_coverage",
        bands=_BANDS,
        description=Text(
            "Graded from the share of the card's key phrases you said (N of M), on speaking, "
            "typing-box and choice cards alike; no AI model decides the grade. Cards without "
            "key phrases are not graded.\n"
            "• Three marks split the coverage into four bands: Again, Hard, Good, Easy, low "
            "to high. Every band always grades.\n"
            "• Drag a mark, or click it and use the arrow keys; its value shows above "
            "it.",
            "Điểm được chấm theo tỷ lệ cụm từ khóa của thẻ mà bạn đã nói (N trên M), ở thẻ nói, "
            "thẻ có ô gõ và ở choice như nhau; không có model AI nào quyết định điểm. Thẻ "
            "không có cụm từ khóa thì không được chấm.\n"
            "• Ba mốc chia độ bao phủ thành bốn dải: Again, Hard, Good, Easy, từ thấp đến "
            "cao. Dải nào cũng luôn chấm điểm.\n"
            "• Kéo một mốc, hoặc nhấn vào nó rồi dùng các phím mũi tên; giá trị hiện "
            "phía trên mốc.",
        ),
    )
    easy_from: float = Field(
        0.95,
        per_note_type=True,
        ge=0.0,
        le=1.0,
        title=Text("Easy from", "Easy từ"),
        format="percent",
        section=_GRADING,
        requires="grade_from_coverage",
        description=Text(
            "Coverage at or above this is graded Easy.",
            "Độ bao phủ từ mức này trở lên được chấm Easy.",
        ),
    )

    # pydantic v1's root_validator is untyped, so mypy calls the decorated method untyped.
    @root_validator(skip_on_failure=True)  # type: ignore[misc]
    @classmethod
    def _order_the_cutoffs(cls, values: dict[str, Any]) -> dict[str, Any]:
        """Keep ``hard_from <= good_from <= easy_from``, read around ``good_from``.

        Moved into order rather than refused, the way the settings track and the grader read
        them: these are synced values, an older build stored ``good_from`` up to 1.0 before
        ``easy_from`` existed, and a section that refuses to load switches the feature off.
        """
        good = values["good_from"]
        values["hard_from"] = min(values["hard_from"], good)
        values["easy_from"] = max(values["easy_from"], good)
        return values

    @property
    def record_in_bar(self) -> bool:
        """Whether the 🎤 is in Anki's bottom bar: shown, and ``position`` is the bar.

        The 🗣 follows it: a learner who hid the 🎤, or moved it to a card corner to keep
        Omnia out of the bar, gets no Voice Answer button there at all.
        """
        return (
            self.show_button and BAR_PLACEMENTS.normalize(self.position) == BOTTOM_BAR
        )
