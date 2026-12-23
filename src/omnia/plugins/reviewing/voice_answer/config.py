"""Voice Answer settings (the plugin's own Pydantic v1 model, rendered by the generic form).

Synced like every feature section, so nothing here is a credential: provider keys and
addresses live in ``[stt.*]`` of ``providers.toml``. Which engine and which model size answer
a recording are chosen in its "Speech model" row (ADR-034); ``speech_provider`` and
``local_model`` stay here only for older builds, and are read as that choice's first value.
Choice-like fields are ``str`` with ``choices`` rather than ``Literal``, so a value saved by a
newer build still loads (ADR-010).

Every setting a card can use differently (its answer and key phrases fields, the recording,
the checks, the grading and the spoken score) may differ per note type and per card of it
(``per_note_type=True``): the pane's Note types / cards button edits them (ADR-090, ADR-098),
and the plugin reads them per card through ``NoteTypeSettings`` (card > note type > these).
The field settings have no value here (``scoped_only``): only a note type or card names
its fields; blank detects them from the card. So do a note type's own speech and Scoring models
(ADR-115): blank uses the choice every note type shares (:meth:`speech_choice`,
:meth:`scoring_choice`).
The shortcuts, the 🎤 button and the shared model choices are read once, for every card.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from pydantic import Field, root_validator, validator

from omnia.core.components.config.base import PersistedModel
from omnia.core.intelligence.providers.presets import AIChoice
from omnia.core.intelligence.providers.stt import available_stt_providers
from omnia.core.intelligence.speech.listening.endpointing import (
    HIGH,
    LOW,
    MEDIUM,
    SENSITIVITIES,
)
from omnia.core.intelligence.speech.pronunciation.modes import DEFAULT_MODE
from omnia.core.language.i18n import LEGACY_FIELD_NOTE, Help, Text
from omnia.plugins.reviewing.voice_answer.cards import (
    ANSWER_LANGUAGES,
    LANGUAGE_LABELS,
    MODE_LABELS,
    match_fields,
    note_type_fields,
    score_setup,
    sections,
    spoken_verdict,
)
from omnia.plugins.reviewing.voice_answer.listening import input_fields
from omnia.plugins.reviewing.voice_answer.listening.answer_side import (
    fields as back_fields,
)
from omnia.plugins.reviewing.voice_answer.listening.answer_side import (
    overlap,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition import (
    fields as recognition_fields,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.strength import (
    HintStrength,
)
from omnia.plugins.reviewing.voice_answer.matching import grading, strategies
from omnia.plugins.reviewing.voice_answer.matching.answer_source import (
    AUTO,
    MANUAL,
    MODES,
)

#: "" first: the default, meaning "this computer's own [stt] setting".
SPEECH_PROVIDERS = ("", *available_stt_providers())

# The groups the settings panel draws the fields in, in the order a take flows.
_LISTENING = sections.LISTENING
_ANSWER_MATCH = sections.ANSWER_MATCH
_KEY_PHRASES = sections.KEY_PHRASES
_GRADING = sections.GRADING
_AFTER = sections.AFTER

#: The hands-free settings act only in Auto mode (``requires`` on that choice).
_IN_AUTO = f"mode={AUTO}"
#: A row that acts only on cards with key phrases (hidden where the Key phrases field is None).
WITH_KEY_PHRASES = note_type_fields.WITH_KEY_PHRASES
#: The question's own listening rows: the Mode row's "On the question" view.
_ON_THE_QUESTION = back_fields.ON_THE_QUESTION
#: The tolerance settings act only with the tolerant strategy.
_TOLERANCE: dict[str, Any] = {
    "section": _ANSWER_MATCH,
    "requires": f"match_strategy={strategies.DEFAULT_STRATEGY}",
}
_SECONDS = Text("s", "giây")


class VoiceAnswerSettings(PersistedModel):
    """Settings for answering a card by voice."""

    # --- Listening: the take is recorded.
    shortcut: str = Field(
        "Ctrl+Shift+R",
        title=Text("Shortcut to record an answer", "Phím tắt để ghi âm câu trả lời"),
        section=_LISTENING,
        renders_as="shortcut",
        description=Help(
            what=Text(
                "Press once to start recording, again to stop and transcribe "
                "(reviewer only).",
                "Nhấn một lần để bắt đầu ghi âm, nhấn lại để dừng và chép lời (chỉ "
                "trong màn hình ôn).",
            ),
            why=Text(
                "Answer without reaching for the mouse.",
                "Trả lời mà không cần với tới chuột.",
            ),
            example=Text(
                "To change it, press Change…, then the keys, e.g. Ctrl+Shift+R or F9.",
                "Muốn đổi, nhấn Đổi…, rồi nhấn tổ hợp phím, ví dụ Ctrl+Shift+R hoặc "
                "F9.",
            ),
            watch_out=Text(
                "One that Anki or another add-on already uses is not bound; you are "
                "told why.",
                "Phím mà Anki hoặc add-on khác đã dùng sẽ không được gán; bạn sẽ được "
                "báo lý do.",
            ),
        ),
    )
    show_button: bool = Field(
        True,
        title=Text("Show the 🎤 button", "Hiện nút 🎤"),
        section=_LISTENING,
        description=Help(
            what=Text(
                "A microphone button in Anki's bottom bar, right after Edit; hovering "
                "it shows the shortcut.",
                "Một nút micro ở thanh dưới cùng của Anki, ngay sau nút Edit; rê "
                "chuột lên nút để xem phím tắt.",
            ),
            why=Text(
                "Record with a click, and see at a glance whether it is listening.",
                "Ghi âm bằng một cú bấm, và thấy ngay nó có đang nghe không.",
            ),
            watch_out=Text(
                "Off: the shortcut alone records.",
                "Tắt: chỉ phím tắt ghi âm.",
            ),
        ),
    )
    # The card settings are declared in ``cards.note_type_fields``, each in its group here.
    # A plain ``str`` with ``choices`` (ADR-010): a code this list does not offer — one a newer
    # build added, or typed by hand before the dropdown — is kept and shown as itself.
    language: str = Field(
        "en",
        per_note_type=True,
        title=Text("Language you answer in", "Ngôn ngữ bạn trả lời"),
        choices=ANSWER_LANGUAGES,
        choice_labels=LANGUAGE_LABELS,
        section=_LISTENING,
        description=Help(
            what=Text(
                "The language you answer these cards in.",
                "Ngôn ngữ bạn dùng để trả lời các thẻ này.",
            ),
            why=Text(
                "The speech model hears your words in the right language.",
                "Model giọng nói nghe lời bạn đúng ngôn ngữ.",
            ),
            example=Text(
                "English on a vocabulary deck and Vietnamese on another.",
                "Tiếng Anh ở deck từ vựng và tiếng Việt ở deck khác.",
            ),
            watch_out=Text(
                "Detect automatically: the model works it out (slower, and short "
                "answers are guessed wrong).",
                "Tự nhận ra: model tự đoán ngôn ngữ (chậm hơn, và câu trả lời ngắn dễ "
                "bị đoán sai).",
            ),
        ),
    )
    # What is listened to (``listening.input_fields``): this computer's microphone and what is
    # done when it is a Bluetooth headset that is the speakers too (stored per machine), and the
    # noise handling (per note type). New keys (ADR-010): an older build ignores them.
    microphone: str = input_fields.MICROPHONE
    bluetooth_headset: str = input_fields.BLUETOOTH_HEADSET
    noise_handling: str = input_fields.NOISE_HANDLING
    voice_strictness: str = input_fields.VOICE_STRICTNESS
    vad_model: str = input_fields.VAD_MODEL
    vad_provider: str = input_fields.VAD_PROVIDER
    vad_mode: str = input_fields.VAD_MODE
    speech_threshold: float = input_fields.SPEECH_THRESHOLD_FIELD
    # New keys only (ADR-010): an older build ignores them and records as it always did. A
    # plain ``str`` with ``choices``; an unknown mode reads as Manual.
    mode: str = Field(
        MANUAL,
        per_note_type=True,
        title=Text("How recording starts", "Cách bắt đầu ghi âm"),
        choices=MODES,
        choice_labels=MODE_LABELS,
        choice_help={
            MANUAL: Text(
                "Press to start, press again to stop",
                "Nhấn để bắt đầu, nhấn lần nữa để dừng",
            ),
            AUTO: Text(
                "Listens once the question's audio ends and Start listening after has "
                "passed; stops when you pause",
                "Tự nghe khi audio của câu hỏi phát xong và qua Bắt đầu nghe sau; "
                "dừng khi "
                "bạn ngừng nói",
            ),
        },
        section=_LISTENING,
        # Which side's listening rows are shown below it: a way of looking, never stored.
        views=back_fields.VIEWS,
        description=Help(
            what=Text(
                "How a recording starts and stops.",
                "Bản ghi âm bắt đầu và dừng thế nào.",
            ),
            why=Text(
                "Auto waits for the card's own audio to end, listens, and ends your "
                "answer after a pause.",
                "Tự động chờ audio của thẻ phát xong, lắng nghe, rồi kết thúc câu trả "
                "lời khi bạn ngừng nói.",
            ),
            details=Text(
                "Listening starts after the card's audio, so headphones are not needed, "
                "unless Listen while the card's audio plays is on.",
                "Bắt đầu nghe sau khi audio của thẻ phát xong, nên không cần tai nghe, "
                "trừ khi bật Nghe trong lúc audio của thẻ đang phát.",
            ),
            watch_out=Text(
                "In Auto, saying nothing in time is an empty answer.",
                "Ở chế độ Tự động, không nói gì kịp lúc là một câu trả lời trống.",
            ),
        ),
    )
    # A new key (ADR-010): an older build ignores it and listens after the audio (TODO 79).
    question_overlap: bool = Field(
        False,
        per_note_type=True,
        title=Text(
            "Listen while the card's audio plays",
            "Nghe trong lúc audio của thẻ đang phát",
        ),
        section=_LISTENING,
        requires=_IN_AUTO,
        view=_ON_THE_QUESTION,
        status_from=overlap.OverlapLine(),
        description=Help(
            what=Text(
                "Listening starts as the question shows, while its own audio still plays.",
                "Bắt đầu nghe ngay khi câu hỏi hiện ra, trong lúc audio của nó còn đang phát.",
            ),
            why=Text(
                "Answer as soon as you know it, without waiting for the audio to end.",
                "Trả lời ngay khi bạn biết, không phải chờ audio phát xong.",
            ),
            details=Text(
                "The audio is never stopped: your answer shows ✓ or ✗ on the 🎤, and the "
                "card turns over once the audio ends. A silence or a noise does not count; "
                "say nothing and it listens after the audio as usual.",
                "Audio không bao giờ bị dừng: câu trả lời của bạn hiện ✓ hoặc ✗ trên nút "
                "🎤, và thẻ lật khi audio phát xong. Im lặng hay tiếng ồn không được tính; "
                "không nói gì thì nó nghe sau audio như thường.",
            ),
            watch_out=overlap.ONLY_WITH_HEADPHONES,
        ),
    )
    # A new key (ADR-010): an older build ignores it and waits its fixed 0.4 s.
    listen_after_seconds: float = Field(
        0.25,
        per_note_type=True,
        ge=0.0,
        le=10.0,
        step=0.25,
        title=Text("Start listening after", "Bắt đầu nghe sau"),
        unit=_SECONDS,
        section=_LISTENING,
        requires=_IN_AUTO,
        view=_ON_THE_QUESTION,
        description=Help(
            what=Text(
                "The wait between the end of the card's own audio (or the card "
                "appearing, when it has none) and listening.",
                "Khoảng chờ từ khi audio của thẻ phát xong (hoặc khi thẻ hiện ra, nếu "
                "thẻ không có audio) tới khi bắt đầu nghe.",
            ),
            why=Text(
                "Time to read the question before it listens.",
                "Thời gian để đọc câu hỏi trước khi nó bắt đầu nghe.",
            ),
            watch_out=Text(
                "Raise it if a template starts its audio late.",
                "Tăng lên nếu template phát audio muộn.",
            ),
        ),
    )
    end_silence_seconds: float = Field(
        1.0,
        per_note_type=True,
        ge=0.5,
        le=3.0,
        title=Text("End after a pause of", "Kết thúc sau khi ngừng nói"),
        unit=_SECONDS,
        section=_LISTENING,
        requires=_IN_AUTO,
        view=_ON_THE_QUESTION,
        description=Help(
            what=Text(
                "A pause this long ends your answer; a shorter pause is hesitation "
                "and your answer goes on.",
                "Ngừng nói lâu bằng khoảng này thì câu trả lời kết thúc; ngừng ngắn "
                "hơn là đang ngập ngừng và câu trả lời vẫn tiếp tục.",
            ),
            why=Text(
                "Your answer is sent as soon as you are done, without a press.",
                "Câu trả lời được gửi ngay khi bạn nói xong, không cần nhấn.",
            ),
            watch_out=Text(
                "Raise it if you are cut off while you think.",
                "Tăng lên nếu bạn bị ngắt khi đang nghĩ.",
            ),
        ),
    )
    start_timeout_seconds: float = Field(
        6.0,
        per_note_type=True,
        ge=2.0,
        le=30.0,
        title=Text("Wait for you to speak", "Chờ bạn bắt đầu nói"),
        unit=_SECONDS,
        section=_LISTENING,
        requires=_IN_AUTO,
        view=_ON_THE_QUESTION,
        description=Help(
            what=Text(
                "Say nothing for this long and the answer is empty: “No answer”.",
                "Không nói gì trong khoảng này thì câu trả lời là trống: “Không có "
                "câu trả lời”.",
            ),
            why=Text(
                "A card you cannot answer moves on instead of waiting forever.",
                "Thẻ bạn không trả lời được sẽ đi tiếp thay vì chờ mãi.",
            ),
            details=Text(
                "It is also where the spoken score's speed factor reaches its lowest.",
                "Đây cũng là mốc hệ số tốc độ của điểm câu trả lời nói xuống thấp "
                "nhất.",
            ),
        ),
    )
    # A new key (ADR-117): an older build ignores it and stops at the first silence. 0 = Stop.
    listen_again_seconds: float = Field(
        3.0,
        per_note_type=True,
        ge=0.0,
        le=10.0,
        step=0.5,
        title=Text(
            "When nothing is heard, listen again after",
            "Khi không nghe thấy gì, nghe lại sau",
        ),
        unit=_SECONDS,
        off_label=Text("Stop", "Dừng"),
        on_value=3.0,
        section=_LISTENING,
        requires=_IN_AUTO,
        view=_ON_THE_QUESTION,
        description=Help(
            what=Text(
                "When a listen ends with nothing heard, it listens again by itself "
                "after this wait, up to 3 times on a card.",
                "Khi một lượt nghe kết thúc mà không nghe thấy gì, nó tự nghe lại sau "
                "khoảng chờ này, tối đa 3 lần trên một thẻ.",
            ),
            why=Text(
                "A moment's silence does not cost you the card.",
                "Một lúc im lặng không làm bạn mất lượt thẻ.",
            ),
            details=(
                Text(
                    "Then it stops as below (When still nothing is heard).",
                    "Sau đó nó dừng như bên dưới (Khi vẫn không nghe thấy gì).",
                ),
                Text(
                    "Any key, a click on the card or showing the answer stops the "
                    "waiting.",
                    "Nhấn phím bất kỳ, bấm vào thẻ hoặc hiện đáp án sẽ dừng việc chờ.",
                ),
            ),
            watch_out=Text(
                "Stop: it stops at the first silence.",
                "Dừng: nó dừng ngay lần im lặng đầu tiên.",
            ),
        ),
    )
    # At most 30 s of waiting and 90 s of answer: a take stays within the two minutes a manual
    # recording is capped at (and so under the cloud transcription APIs' 25 MB upload limit).
    # Its clock backstop, for a stream that stalls, adds a 2 s grace (122 s at the most).
    max_duration_seconds: float = Field(
        60.0,
        per_note_type=True,
        ge=10.0,
        le=90.0,
        title=Text("Longest answer it records", "Câu trả lời dài nhất được ghi"),
        unit=_SECONDS,
        section=_LISTENING,
        requires=_IN_AUTO,
        view=_ON_THE_QUESTION,
        description=Help(
            what=Text(
                "The longest an answer may run, from the moment you start speaking.",
                "Câu trả lời được dài nhất bao lâu, tính từ lúc bạn bắt đầu nói.",
            ),
            why=Text(
                "A noise that never stops cannot keep a listen open.",
                "Tiếng ồn không dứt không thể giữ cho việc nghe mãi mở.",
            ),
            details=Text(
                "Then the answer is transcribed, pause or not.",
                "Hết khoảng này câu trả lời được chép lời, dù bạn ngừng hay chưa.",
            ),
        ),
    )
    # A plain ``str`` with ``choices`` (ADR-010); an unknown value reads as medium.
    sensitivity: str = Field(
        MEDIUM,
        per_note_type=True,
        title=Text("How loud you must speak", "Độ to cần khi trả lời"),
        choices=SENSITIVITIES,
        choice_labels={
            LOW: Text("Low", "Thấp"),
            MEDIUM: Text("Medium", "Vừa"),
            HIGH: Text("High", "Cao"),
        },
        section=_LISTENING,
        requires=_IN_AUTO,
        view=_ON_THE_QUESTION,
        description=Help(
            what=Text(
                "How loud you must speak for your answer to start.",
                "Bạn phải nói to tới mức nào thì câu trả lời mới bắt đầu.",
            ),
            why=Text(
                "Match it to the room, so noise is not taken for an answer.",
                "Chỉnh theo phòng, để tiếng ồn không bị coi là câu trả lời.",
            ),
            example=(
                Text(
                    "Low: a noisy room; only a clear voice counts.",
                    "Thấp: phòng ồn; chỉ giọng nói rõ mới được tính.",
                ),
                Text(
                    "High: a quiet voice in a quiet room.",
                    "Cao: giọng nhỏ trong phòng yên tĩnh.",
                ),
            ),
        ),
    )
    # On the answer side (the Mode row's "On the answer" view): the verdict said as the answer
    # shows, moving on after it (TODO 48), then saying "done", the fallback. New keys
    # (ADR-010): an older build ignores them.
    say_verdict: bool = spoken_verdict.SAY_VERDICT
    verdict_pause_seconds: float = spoken_verdict.PAUSE
    verdict_when_correct: bool = spoken_verdict.WHEN_CORRECT
    move_on_when_right: bool = back_fields.MOVE_ON_WHEN_RIGHT
    say_again_when_wrong: bool = back_fields.SAY_AGAIN
    # Its tick box "while the audio plays" (TODO 77), drawn on its row. New key (ADR-010).
    say_again_overlap: bool = back_fields.SAY_AGAIN_OVERLAP
    say_again_tries: int = back_fields.SAY_AGAIN_TRIES
    say_again_practise: bool = back_fields.SAY_AGAIN_PRACTISE
    # Say a word to move on, drawn in this order: how it listens first (its Mode, Manual or
    # Auto, with Auto's Start listening after under it; then the pause, loudness and idle rows
    # both modes share; then Voice | Keyboard), then what moves on (the items, "done" too) and
    # speaking aloud with them.
    done_enabled: bool = back_fields.ENABLED
    done_overlap: bool = back_fields.DONE_OVERLAP
    done_mode: str = back_fields.MODE
    done_listen_after_seconds: float = back_fields.LISTEN_AFTER
    done_end_silence_seconds: float = back_fields.END_SILENCE
    done_sensitivity: str = back_fields.SENSITIVITY
    done_idle_minutes: int = back_fields.IDLE_MINUTES
    # This computer's Voice | Keyboard for the items, and the key switching it (TODO 78). New
    # keys (ADR-010): an older build ignores them and listens.
    done_answer_by: str = back_fields.ANSWER_BY
    answer_by_shortcut: str = back_fields.ANSWER_BY_SHORTCUT
    done_items: list[Any] = back_fields.ITEMS
    # A new key (ADR-010): an older build ignores it and listens until an item or "done".
    done_tries: int = back_fields.TRIES
    done_word_too: bool = back_fields.WORD_TOO
    # Speaking aloud with the items (TODO 58). New keys (ADR-010): an older build ignores them.
    done_aloud: bool = back_fields.ALOUD
    done_aloud_ask: bool = back_fields.ASK
    done_aloud_ask_pause_seconds: float = back_fields.ASK_PAUSE
    done_aloud_result: bool = back_fields.RESULT
    done_aloud_make_sounds: bool = back_fields.MAKE_SOUNDS

    # --- Recognition: what was said is written down.
    # Declared beside the hints they configure (``listening.recognition``): Bias recognition,
    # then its levels' own rows (Acoustic check's model and acceptance, Light's fields,
    # Lead-in's fields, Sound-alikes' count). It replaced ``bias_recognition`` (read once, ``_read_former_bias``).
    hint_strength: str = recognition_fields.HINT_STRENGTH
    # How the take is weighed (by words or by sounds), and that method's Scoring model.
    scoring_method: str = recognition_fields.SCORING_METHOD
    scoring_model: str = recognition_fields.SCORING_MODEL
    scoring_provider: str = recognition_fields.SCORING_PROVIDER
    scoring_mode: str = recognition_fields.SCORING_MODE
    sounds_scoring_model: str = recognition_fields.SOUNDS_SCORING_MODEL
    sounds_scoring_provider: str = recognition_fields.SOUNDS_SCORING_PROVIDER
    sounds_scoring_mode: str = recognition_fields.SOUNDS_SCORING_MODE
    acoustic_ratio: float = recognition_fields.ACCEPT_RATIO
    context_fields: str = recognition_fields.CONTEXT_FIELDS
    lead_in_fields: str = recognition_fields.LEAD_IN_FIELDS
    neighbours: int = recognition_fields.NEIGHBOURS
    # A note type's or card's own Scoring model of each method (blank: the one above), ADR-115.
    own_scoring_model: str = recognition_fields.OWN_SCORING_MODEL
    own_scoring_provider: str = recognition_fields.OWN_SCORING_PROVIDER
    own_scoring_mode: str = recognition_fields.OWN_SCORING_MODE
    own_sounds_scoring_model: str = recognition_fields.OWN_SOUNDS_SCORING_MODEL
    own_sounds_scoring_provider: str = recognition_fields.OWN_SOUNDS_SCORING_PROVIDER
    own_sounds_scoring_mode: str = recognition_fields.OWN_SOUNDS_SCORING_MODE
    # Off the form (``_OFF_FORM_FIELDS``): the switch Bias recognition replaced, kept only so a
    # note type or card stored with it reads its own level (on: Full, off: Off). A plain bool
    # with its old default: a stored scope is a full copy (ADR-098), and TOML stores no None.
    bias_recognition: bool = Field(
        True, per_note_type=True, description=LEGACY_FIELD_NOTE
    )
    ignore_speech_case: bool = recognition_fields.TIDY
    # A note type's or card's own speech model (blank: Voice Answer's Speech model), ADR-115.
    own_speech_model: str = recognition_fields.OWN_SPEECH_MODEL
    own_speech_provider: str = recognition_fields.OWN_SPEECH_PROVIDER
    own_speech_mode: str = recognition_fields.OWN_SPEECH_MODE

    # --- The card's answer: what a spoken answer is compared with.
    answer_fields: str = note_type_fields.ANSWER_FIELDS
    key_phrases_field: str = note_type_fields.KEY_PHRASES_FIELD

    # --- Grading: how what was said is matched and becomes the grade.
    # Answer match: the whole model answer, word by word (folded).
    word_match: float = match_fields.WORD_MATCH
    # New keys (ADR-010): an older build ignores them and checks as it always did.
    match_strategy: str = Field(
        strategies.DEFAULT_STRATEGY,
        per_note_type=True,
        title=Text("How a short answer is matched", "Cách so đáp án ngắn"),
        choices=tuple(strategies.STRATEGIES),
        choice_labels=strategies.STRATEGIES.labels(),
        choice_help=strategies.STRATEGIES.help(),
        section=_ANSWER_MATCH,
        description=match_fields.STRATEGY_HELP,
        guide=match_fields.TOLERANT_GUIDE,
    )
    match_coverage: float = Field(
        0.9,
        per_note_type=True,
        ge=0.5,
        le=1.0,
        title=Text("Share of a sentence to say", "Phần câu cần nói"),
        format="percent",
        **_TOLERANCE,
        description=match_fields.SENTENCE_HELP,
    )
    max_attempts: int = Field(
        3,
        per_note_type=True,
        ge=1,
        le=10,
        title=Text("Tries allowed per word", "Lần thử tối đa cho mỗi từ"),
        **_TOLERANCE,
        description=match_fields.TRIES_HELP,
    )
    extra_token_cap: float = Field(
        3.0,
        per_note_type=True,
        ge=0.0,
        le=10.0,
        step=0.5,
        title=Text("Extra words per answer word", "Số từ thừa trên mỗi từ của đáp án"),
        **_TOLERANCE,
        description=match_fields.EXTRA_HELP,
    )
    stem: bool = note_type_fields.STEM
    # Key phrases: each key phrase, which also decides the spoken verdict (folded).
    phrase_threshold: float = Field(
        0.6,
        per_note_type=True,
        ge=0.3,
        le=1.0,
        title=Text("Share of a key phrase to say", "Phần cụm từ khóa cần nói"),
        format="percent",
        section=_KEY_PHRASES,
        requires=WITH_KEY_PHRASES,
        shared_note=note_type_fields.ONLY_WITH_KEY_PHRASES,
        description=Help(
            what=Text(
                "How much of a key phrase you must say for it to count.",
                "Bạn phải nói được bao nhiêu phần của một cụm từ khóa thì nó mới được "
                "tính.",
            ),
            why=Text(
                "A phrase said with a word missing can still count.",
                "Cụm từ nói thiếu một từ vẫn có thể được tính.",
            ),
            example=Text(
                "0.6: two words of three.",
                "0.6: hai trên ba từ.",
            ),
            details=Text(
                "Word forms match unless Reduce words to their stem is off.",
                "Các dạng của từ vẫn khớp, trừ khi tắt Đưa về từ gốc.",
            ),
        ),
    )
    semantic_check: bool = Field(
        False,
        per_note_type=True,
        title=Text("Also check meaning", "Kiểm tra cả nghĩa"),
        section=_KEY_PHRASES,
        requires=WITH_KEY_PHRASES,
        shared_note=note_type_fields.ONLY_WITH_KEY_PHRASES,
        description=Help(
            what=Text(
                "Also counts a key phrase said in other words.",
                "Tính cả cụm từ khóa được nói theo cách khác.",
            ),
            why=Text(
                "A paraphrase shows you know the idea; it also shows how close your "
                "answer's meaning is to the model answer.",
                "Nói theo cách khác cho thấy bạn hiểu ý; nó cũng cho thấy nghĩa câu "
                "trả lời của bạn gần với đáp án mẫu tới đâu.",
            ),
            example=Text(
                "“over time” for “in the long run”.",
                "“over time” cho “in the long run”.",
            ),
            details=Text(
                "Uses Voice Answer's Sentence embedding model, chosen just below once "
                "this is on (Omnia's default until you pick one). It lists the models "
                "installed on your endpoints, such as omnia-infer on this computer.",
                "Dùng model nhúng câu (sentence embedding) của Voice Answer, chọn "
                "ngay bên dưới khi mục này được bật (mặc định của Omnia cho tới khi "
                "bạn chọn). Danh sách gồm các model đã cài trên endpoint của bạn, như "
                "omnia-infer trên máy tính này.",
            ),
            watch_out=Text(
                "MiniLM reads English only; a multilingual model reads every language.",
                "MiniLM chỉ đọc tiếng Anh; model đa ngôn ngữ đọc được mọi ngôn ngữ.",
            ),
        ),
    )
    semantic_threshold: float = Field(
        0.6,
        per_note_type=True,
        ge=0.3,
        le=0.95,
        # A twentieth: the tenths grid stops at 0.9 and never reaches the top of the scale.
        step=0.05,
        title=Text("How close the meaning must be", "Độ gần nghĩa cần đạt"),
        format="percent",
        section=_KEY_PHRASES,
        requires="semantic_check",
        description=Help(
            what=Text(
                "How close in meaning a missed phrase must be to count as paraphrased.",
                "Một cụm bị sót phải gần nghĩa tới mức nào thì được tính là đã nói "
                "theo cách khác.",
            ),
            why=Text(
                "Higher accepts only close paraphrases; lower accepts looser ones.",
                "Cao hơn chỉ nhận cách nói gần nghĩa; thấp hơn nhận cả cách nói lỏng "
                "hơn.",
            ),
        ),
    )
    # Grade spoken answers, after the matching it grades by; the spoken score and the grade
    # bands below are its children (TODO 52). The key keeps its first name (ADR-010); only its
    # words changed (ADR-095).
    grade_from_coverage: bool = Field(
        False,
        per_note_type=True,
        title=Text("Grade spoken answers", "Chấm câu trả lời nói"),
        section=_GRADING,
        description=Help(
            what=Text(
                "On any card where an answer was heard, the spoken score grades the "
                "card, not the button you press, by the Grade bands below.",
                "Ở mọi thẻ mà câu trả lời được nghe thấy, điểm câu trả lời nói chấm "
                "điểm thẻ, không phải nút bạn nhấn, theo Các dải điểm bên dưới.",
            ),
            why=Text(
                "Your grade comes from what you said: its key phrases, or how closely "
                "you said a short answer.",
                "Điểm của bạn đến từ những gì bạn nói: các cụm từ khóa, hoặc mức bạn "
                "nói khớp một đáp án ngắn.",
            ),
            details=Text(
                "On a typing-box or choice card, Answer Grading measures it too: the "
                "grader lower in Grading Status › Grading order wins.",
                "Ở thẻ có ô gõ hoặc ở choice, Answer Grading cũng đo nó: bộ chấm đứng "
                "thấp hơn trong Grading Status › Thứ tự chấm quyết định.",
            ),
            watch_out=Text(
                "Off: what you said is only shown; your own press grades the card.",
                "Tắt: những gì bạn nói chỉ được hiển thị; nút bạn tự nhấn chấm điểm "
                "thẻ.",
            ),
        ),
    )
    # Spoken score (``matching.score``, folded): speed, hesitation, self-correction.
    grace_seconds: float = score_setup.GRACE_SECONDS
    grace_per_extra_phrase_seconds: float = score_setup.GRACE_PER_PHRASE
    slow_floor: float = score_setup.SLOW_SCORE
    # Hesitation, beside self-correction (``matching.score.hesitation``).
    hesitation_cost: float = score_setup.HESITATION_COST
    hesitation_cap: float = score_setup.HESITATION_CAP
    hesitation_long_pause_seconds: float = score_setup.LONG_PAUSE
    self_correction_penalty: float = match_fields.PENALTY
    penalty_per_try: bool = match_fields.PER_TRY
    # Three cutoffs, ONE track (the grader's ``BANDS``, on ``good_from``). ``hard_from`` and
    # ``good_from`` keep the two sliders' keys; ``easy_from`` is new (ADR-010).
    hard_from: float = Field(
        0.5,
        per_note_type=True,
        ge=0.0,
        le=1.0,
        title=Text("Hard from", "Hard từ"),
        format="percent",
        section=sections.BANDS,
        requires="grade_from_coverage",
        description=Help(
            what=Text(
                "Coverage at or above this (and below Good) is graded Hard; below is "
                "Again.",
                "Độ bao phủ từ mức này trở lên (và dưới Good) được chấm Hard; thấp "
                "hơn là Again.",
            ),
            why=Text(
                "Sets where a partial answer stops counting as forgotten.",
                "Đặt mốc mà câu trả lời một phần không còn bị tính là đã quên.",
            ),
        ),
    )
    good_from: float = Field(
        0.8,
        per_note_type=True,
        ge=0.0,
        le=1.0,
        title=Text("Good from", "Good từ"),
        format="percent",
        section=sections.BANDS,
        requires="grade_from_coverage",
        bands=grading.CoverageGrader.BANDS,
        description=Help(
            what=Text(
                "Graded from the card's key phrases you said, else from how closely "
                "you said a short answer (up to 15 words), on speaking, typing-box "
                "and choice cards alike; no AI model decides the grade.",
                "Điểm được chấm theo các cụm từ khóa của thẻ mà bạn đã nói, nếu không "
                "có thì theo mức bạn nói khớp một đáp án ngắn (tối đa 15 từ), ở thẻ "
                "nói, thẻ có ô gõ và ở choice như nhau; không có model AI nào quyết "
                "định điểm.",
            ),
            why=Text(
                "Three marks split the spoken score into four bands: Again, Hard, "
                "Good, Easy, low to high.",
                "Ba mốc chia điểm câu trả lời nói thành bốn dải: Again, Hard, Good, "
                "Easy, từ thấp đến cao.",
            ),
            details=(
                Text(
                    "Drag a mark, or click it and use the arrow keys; its value shows "
                    "above it.",
                    "Kéo một mốc, hoặc nhấn vào nó rồi dùng các phím mũi tên; giá trị "
                    "hiện phía trên mốc.",
                ),
                Text(
                    "Every band always grades.",
                    "Dải nào cũng luôn chấm điểm.",
                ),
            ),
            watch_out=Text(
                "A long answer without key phrases is not graded.",
                "Đáp án dài mà không có cụm từ khóa thì không được chấm.",
            ),
        ),
    )
    easy_from: float = Field(
        0.95,
        per_note_type=True,
        ge=0.0,
        le=1.0,
        title=Text("Easy from", "Easy từ"),
        format="percent",
        section=sections.BANDS,
        requires="grade_from_coverage",
        description=Help(
            what=Text(
                "Coverage at or above this is graded Easy.",
                "Độ bao phủ từ mức này trở lên được chấm Easy.",
            ),
            why=Text(
                "Keeps Easy for answers that cover nearly everything.",
                "Dành Easy cho câu trả lời bao phủ gần như mọi thứ.",
            ),
        ),
    )

    # --- After answering: what the card does next, and how it moves on.
    submit_after_transcribing: bool = note_type_fields.SUBMIT_AFTER_TRANSCRIBING
    on_silence: str = note_type_fields.ON_SILENCE
    # A new key (ADR-010): an older build ignores it.
    check_shortcut: str = Field(
        "Ctrl+Shift+K",
        title=Text("Pronunciation check shortcut", "Phím kiểm tra phát âm"),
        section=_AFTER,
        renders_as="shortcut",
        description=Help(
            what=Text(
                "Opens or closes the Pronunciation check on the back of a card you "
                "answered by voice, as the 🗣 in Anki's bottom bar does (reviewer "
                "only).",
                "Mở hoặc đóng phần Kiểm tra phát âm ở mặt sau của thẻ bạn đã trả lời "
                "bằng giọng nói, như nút 🗣 ở thanh dưới cùng của Anki (chỉ trong màn "
                "hình ôn).",
            ),
            why=Text(
                "See what the model heard without reaching for the mouse.",
                "Xem model đã nghe gì mà không cần với tới chuột.",
            ),
            watch_out=Text(
                "One that Anki or another add-on already uses is not bound; you are "
                "told why.",
                "Phím mà Anki hoặc add-on khác đã dùng sẽ không được gán; bạn sẽ được "
                "báo lý do.",
            ),
        ),
    )
    llm_feedback: bool = note_type_fields.LLM_FEEDBACK

    # --- Off the form (``_OFF_FORM_FIELDS``).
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
    # Off the form (``_OFF_FORM_FIELDS``): the Pronunciation check window's own picks, which
    # it starts on next time. Its re-check model (``feedback.recheck_choice.RecheckChoice``),
    # and (``feedback.check_options.StoredCheckOptions``) whether it hints the expected answer, what
    # it listens to (Words | Sounds, ADR-101; a mode this build does not know reads as Words)
    # and the sounds model (no default until the learner picks one, ADR-075).
    check_provider: str = ""
    check_model: str = ""
    check_mode: str = ""
    check_hint: bool = True
    check_listens_to: str = DEFAULT_MODE
    sounds_provider: str = ""
    sounds_mode: str = ""
    sounds_model: str = ""
    # Off the form (``_OFF_FORM_FIELDS``): set by dragging the check's side panel; synced.
    check_panel_width: int = Field(
        420,
        ge=280,
        le=900,
        title=Text("Pronunciation check width", "Độ rộng Kiểm tra phát âm"),
    )

    @staticmethod
    def former_speech_choice(
        section: Mapping[str, Any], active: Mapping[str, str]
    ) -> dict[str, AIChoice]:
        """A stored ``section``'s ``speech_provider`` / ``local_model`` from before presets, as
        the stt choice (``active``: this machine's providers by kind).

        The same table every recording used to apply: the provider set here, else this
        machine's; the local size only when that provider is the local engine. Nothing set — or
        only a size the machine's own cloud provider would never use — is no choice at all.
        """
        provider = str(section.get("speech_provider") or "").strip()
        resolved = provider or str(active.get("stt", ""))
        size = str(section.get("local_model") or "").strip()
        # "faster_whisper" (deleted, §5.1): the local engine's stored name, kept here as a
        # literal since nothing imports the constant anymore (ADR-010: still a valid pin).
        model = size if resolved == "faster_whisper" else ""
        if not provider and not model:
            return {}
        return {"stt": AIChoice(resolved, model)}

    def speech_choice(self) -> AIChoice:
        """The speech model these settings name: a note type's or card's own, else the blank
        choice, which is Voice Answer's Speech model (its AI preset, then Omnia's default).
        """
        if not self.own_speech_provider:
            return AIChoice()
        return AIChoice(
            self.own_speech_provider, self.own_speech_model, self.own_speech_mode
        )

    def scoring_choice(self) -> AIChoice:
        """The Scoring model of these settings' Scoring method: :meth:`sounds_choice` by
        sounds, :meth:`words_choice` by words."""
        return self.sounds_choice() if self.by_sounds else self.words_choice()

    def words_choice(self) -> AIChoice:
        """The By words Scoring model (a speech model that scores): a note type's or card's
        own, else the one every note type shares (blank: none chosen)."""
        if self.own_scoring_provider and self.own_scoring_model:
            return AIChoice(
                self.own_scoring_provider, self.own_scoring_model, self.own_scoring_mode
            )
        return AIChoice(self.scoring_provider, self.scoring_model, self.scoring_mode)

    def sounds_choice(self) -> AIChoice:
        """The By sounds Scoring model (a phoneme model): a note type's or card's own, else
        the one every note type shares (blank: none chosen)."""
        if self.own_sounds_scoring_provider and self.own_sounds_scoring_model:
            return AIChoice(
                self.own_sounds_scoring_provider,
                self.own_sounds_scoring_model,
                self.own_sounds_scoring_mode,
            )
        return AIChoice(
            self.sounds_scoring_provider,
            self.sounds_scoring_model,
            self.sounds_scoring_mode,
        )

    @property
    def by_sounds(self) -> bool:
        """Whether the Scoring method is By sounds (a phoneme model); else By words."""
        return self.scoring_method == recognition_fields.BY_SOUNDS

    # pydantic v1's validator is untyped, so mypy calls the decorated method untyped.
    @validator("done_items", pre=True)  # type: ignore[misc]
    @classmethod
    def _keep_the_tables(cls, value: Any) -> list[Any]:
        """Only the tables of a stored list (anything else: none): a synced value of another
        shape costs the items, never the section (ADR-010)."""
        if not isinstance(value, list):
            return []
        return [entry for entry in value if isinstance(entry, dict)]

    # pydantic v1's validator is untyped, so mypy calls the decorated method untyped.
    @validator("bluetooth_headset")  # type: ignore[misc]
    @classmethod
    def _known_headset_mode(cls, value: str) -> str:
        """A Bluetooth headset value this build does not offer (an earlier ``off``) reads as
        the default, Wait for the switch; the stored value is left as it is."""
        if value in input_fields.HEADSET_MODES:
            return value
        return input_fields.HEADSET_WAIT

    # pydantic v1's root_validator is untyped, so mypy calls the decorated method untyped.
    @root_validator(pre=True)  # type: ignore[misc]
    @classmethod
    def _read_former_bias(cls, values: dict[str, Any]) -> dict[str, Any]:
        """Bias recognition from ``bias_recognition`` where none is stored yet: on is Full, off
        is Off. Read before parsing, so each note type or card stored with the switch reads its
        own level (and the full-copy completion stores it, ADR-098)."""
        return dict(HintStrength.migrated(dict(values)))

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
