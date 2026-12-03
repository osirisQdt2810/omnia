"""Voice Answer settings (the plugin's own Pydantic v1 model, rendered by the generic form).

Synced like every feature section, so nothing here is a credential: provider keys and
addresses live in ``[stt.*]`` of ``providers.toml``. Which engine and which model size a
computer runs are properties of that COMPUTER (a laptop may not manage ``large-v3``, another
may have no runtime installed), so both default to ``""`` — "this computer's own ``[stt]``" —
and a value set here deliberately overrides that on every device. Choice-like fields are
``str`` with ``choices`` rather than ``Literal``, so a value saved by a newer build still loads
(ADR-010).
"""

from __future__ import annotations

from typing import Optional

from pydantic import Field

from omnia.core.config.base import PersistedModel
from omnia.core.i18n import Text
from omnia.core.providers.stt import LOCAL_STT_MODELS, available_stt_providers
from omnia.plugins.voice_answer.answer import AnswerFields, parse_field_list

#: The local engine's registry name: the only provider that reads ``local_model``.
LOCAL_PROVIDER = "faster_whisper"
#: "" first: the default, meaning "this computer's own [stt] setting".
SPEECH_PROVIDERS = ("", *available_stt_providers())
#: Provider names and model sizes are names, shown as they are in either language.
_AS_NAMED = {
    name: Text(name, name)  # i18n: keep (a name, the same in both languages)
    for name in (*SPEECH_PROVIDERS, *LOCAL_STT_MODELS)
    if name
}


class NoteTypeFields(PersistedModel):
    """Per-note-type field names, for a note type whose fields are named differently."""

    answer_fields: str = "Back, Say"
    key_phrases_field: str = "KeyPhrases"


class VoiceAnswerSettings(PersistedModel):
    """Settings for answering a card by voice."""

    shortcut: str = Field(
        "Ctrl+Shift+R",
        title=Text("Record shortcut", "Phím ghi âm"),
        description=Text(
            "Press once to start recording, again to stop and transcribe (reviewer only).\n"
            "• Any Qt key sequence, e.g. Ctrl+Shift+R or F9.\n"
            "• One that Anki or another add-on already uses is not bound; you are told why.",
            "Nhấn một lần để bắt đầu ghi âm, nhấn lại để dừng và chép lời (chỉ trong màn hình "
            "ôn).\n"
            "• Chuỗi phím Qt bất kỳ, ví dụ Ctrl+Shift+R hoặc F9.\n"
            "• Phím mà Anki hoặc add-on khác đã dùng sẽ không được gán; bạn sẽ được báo lý do.",
        ),
    )
    language: str = Field(
        "en",
        title=Text("Language", "Ngôn ngữ"),
        description=Text(
            "The language you answer in, as a two-letter code (en, vi, fr …).\n"
            "• Empty: the model detects it (slower, and short answers are guessed wrong).",
            "Ngôn ngữ bạn dùng để trả lời, dạng mã hai chữ cái (en, vi, fr …).\n"
            "• Để trống: model tự nhận ra (chậm hơn, và câu trả lời ngắn dễ bị đoán sai).",
        ),
    )
    speech_provider: str = Field(
        "",
        title=Text("Speech recognition", "Nhận dạng giọng nói"),
        choices=SPEECH_PROVIDERS,
        choice_labels=_AS_NAMED,
        description=Text(
            "Who turns your voice into text. Leave on Omnia's default to use what each "
            "computer is set up with (its [stt] provider; out of the box the local engine).\n"
            "• faster_whisper: on this computer, offline and free. Enable its runtime once in "
            "AI settings → Native runtimes; the model downloads the first time you speak.\n"
            "• openai / openai_compatible: a cloud or self-hosted server, set up under [stt] "
            "in providers.toml. Your recording is sent there.\n"
            "• This setting follows you to every computer you sync.",
            "Ai chuyển giọng nói của bạn thành chữ. Để Mặc định của Omnia để dùng thứ mà mỗi "
            "máy tính đã thiết lập (nhà cung cấp [stt] của máy; ban đầu là engine chạy trên "
            "máy).\n"
            "• faster_whisper: chạy trên máy tính này, không cần mạng và miễn phí. Bật runtime "
            "của nó một lần trong Cài đặt AI → Runtime cục bộ; model được tải về lần đầu bạn "
            "nói.\n"
            "• openai / openai_compatible: một máy chủ đám mây hoặc tự dựng, thiết lập trong "
            "[stt] của providers.toml. Bản ghi âm của bạn được gửi tới đó.\n"
            "• Cài đặt này đi theo bạn tới mọi máy tính bạn đồng bộ.",
        ),
    )
    local_model: str = Field(
        "",
        title=Text("Local model", "Model trên máy"),
        choices=("", *LOCAL_STT_MODELS),
        choice_labels=_AS_NAMED,
        description=Text(
            "The size of the local model (faster_whisper only). Leave on Omnia's default to "
            "use each computer's own choice ([stt.faster_whisper], small.en out of the box).\n"
            "• Bigger is more accurate and slower, and downloads once: tiny ~80 MB, base "
            "~150 MB, small ~490 MB, medium ~1.5 GB, large-v3 ~3.1 GB.\n"
            "• .en models are English-only and better at English for their size.\n"
            "• A size set here applies on every computer you sync.",
            "Kích thước của model chạy trên máy (chỉ cho faster_whisper). Để Mặc định của "
            "Omnia để dùng lựa chọn riêng của mỗi máy tính ([stt.faster_whisper], ban đầu là "
            "small.en).\n"
            "• Lớn hơn thì chính xác hơn nhưng chậm hơn, và chỉ tải về một lần: tiny ~80 MB, "
            "base ~150 MB, small ~490 MB, medium ~1.5 GB, large-v3 ~3.1 GB.\n"
            "• Model .en chỉ dùng cho tiếng Anh, và với cùng kích thước thì giỏi tiếng Anh "
            "hơn.\n"
            "• Kích thước đặt ở đây áp dụng trên mọi máy tính bạn đồng bộ.",
        ),
    )
    submit_after_transcribing: bool = Field(
        True,
        title=Text(
            "Show the answer after transcribing", "Hiện đáp án sau khi chép lời"
        ),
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
        description=Text(
            "A microphone button in the corner of the card. The shortcut works either way.",
            "Một nút micro ở góc thẻ. Dù bật hay tắt, phím tắt vẫn dùng được.",
        ),
    )
    answer_fields: str = Field(
        "Back, Say",
        title=Text("Model answer fields", "Field đáp án mẫu"),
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
        description=Text(
            "The field listing the phrases a good answer uses, separated by || or one per "
            "line. Empty: compare with the model answer's words only.",
            "Field liệt kê các cụm từ mà một câu trả lời tốt sẽ dùng, cách nhau bằng || hoặc "
            "mỗi dòng một cụm. Để trống: chỉ so với các từ trong đáp án mẫu.",
        ),
    )
    phrase_threshold: float = Field(
        0.6,
        ge=0.3,
        le=1.0,
        title=Text("Phrase match", "Khớp cụm từ"),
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
        title=Text("Meaning match", "Khớp nghĩa"),
        description=Text(
            "How close in meaning a missed phrase must be to count as paraphrased.",
            "Một cụm bị sót phải gần nghĩa tới mức nào thì được tính là đã nói theo cách khác.",
        ),
    )
    llm_feedback: bool = Field(
        False,
        title=Text("Ask the AI for feedback", "Nhờ AI nhận xét"),
        description=Text(
            "Sends your transcript and the model answer to Omnia's default text model "
            "(AI settings → Text), and shows the points you covered, the ones you missed, and one tip.\n"
            "• Costs one request per answer; never changes the grade.",
            "Gửi bản chép lời và đáp án mẫu tới model văn bản mặc định của Omnia "
            "(Cài đặt AI → Văn bản), rồi hiện các ý bạn đã nói tới, các ý còn thiếu và một mẹo.\n"
            "• Tốn một request cho mỗi câu trả lời; không bao giờ đổi điểm.",
        ),
    )
    grade_from_coverage: bool = Field(
        False,
        title=Text(
            "Grade speaking cards from coverage", "Chấm thẻ nói theo độ bao phủ"
        ),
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
        description=Text(
            "Coverage at or above this (and below Good) is graded Hard; below is Again.",
            "Độ bao phủ từ mức này trở lên (và dưới Good) được chấm Hard; thấp hơn là Again.",
        ),
    )
    # Per-note-type field names, for note types that name the fields differently. Edited in
    # the config (a dict is not drawn by the generic form); the two fields above apply to every
    # note type not listed here.
    note_types: dict[str, NoteTypeFields] = Field(default_factory=dict)

    def fields_for(self, note_type: str) -> AnswerFields:
        """The answer/key-phrase field names to read on a note of ``note_type``."""
        override: Optional[NoteTypeFields] = self.note_types.get(note_type)
        source = override if override is not None else self
        return AnswerFields(
            answer=parse_field_list(
                getattr(source, "answer_fields", self.answer_fields)
            ),
            key_phrases=str(
                getattr(source, "key_phrases_field", self.key_phrases_field)
            ).strip(),
        )

    def speech_request(self, machine_provider: str) -> tuple[str, str]:
        """``(provider, model)`` to ask the hub for.

        Args:
            machine_provider: This computer's ``[stt].provider``, used when this setting is
                left on the default.

        Returns:
            The provider name, and the local model size to pin — only when the request goes
            to the local engine and a size is set here (``""``: the machine's own).
        """
        provider = self.speech_provider.strip() or machine_provider
        model = self.local_model.strip() if provider == LOCAL_PROVIDER else ""
        return provider, model
