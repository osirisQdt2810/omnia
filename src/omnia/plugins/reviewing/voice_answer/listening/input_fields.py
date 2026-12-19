"""The settings of what is listened to (under Listening & recognition), declared once (pure).

Each field is assigned to its key in Voice Answer's settings model (:class:`~omnia.plugins.
reviewing.voice_answer.config.VoiceAnswerSettings`), just before the Mode row, so the form draws
them in that order while their words live beside the listening they configure.

* **Microphone**: the input every recording and hands-free listen opens (a dropdown of the
  microphones connected now; ``""`` is the system default). It describes THIS computer
  (``per_machine=True``): stored in ``machine.toml``, never synced or shared, so the Mac's
  built-in microphone is not asked for on the Windows PC; the same on every note type. Its
  **Check level…** button opens a level check of the microphone on screen (ADR-117).
* **Noise handling**: how a voice is told from noise (``[ Standard | Robust | Neural ]``,
  :data:`~omnia.core.intelligence.speech.listening.NOISE_MODES`), with the rows of its tab below
  it: Robust's Voice strictness; Neural's voice-activity model and Speech threshold. Synced like
  any setting. The mode, the strictness and the threshold may differ per note type and per card
  (a quiet vocabulary deck, a noisy commute deck); the voice-activity model is one choice for
  every note type, as a model is (ADR-090). A value an earlier build kept per machine is moved
  into the feature's own settings once (``ConfigRepository.release_machine_keys``).

New keys (ADR-010): an older build ignores them and listens as it always did.

Pure: no ``aqt``/``anki`` imports (the microphones are listed lazily, when the form is drawn).
"""

from __future__ import annotations

from pydantic import Field

from omnia.core.intelligence.speech.audio.devices import Microphones
from omnia.core.intelligence.speech.listening.activity import (
    ACTIVITIES,
    STRICTNESS_LABELS,
    STRICTNESSES,
)
from omnia.core.intelligence.speech.listening.endpointing import (
    MEDIUM,
    NEURAL,
    NOISE_MODES,
    ROBUST,
    SPEECH_THRESHOLD,
    STANDARD,
)
from omnia.core.language.i18n import Text
from omnia.plugins.reviewing.voice_answer.cards.sections import LISTENING

_ROBUST = f"noise_handling={ROBUST}"
_NEURAL = f"noise_handling={NEURAL}"

MICROPHONE = Field(
    "",
    per_machine=True,
    title=Text("Microphone", "Micro"),
    choices_from=Microphones.choices,
    choice_labels={"": Text("System default", "Mặc định của hệ thống")},
    action_label=Text("Check level…", "Kiểm tra mức âm…"),
    section=LISTENING,
    description=Text(
        "The microphone Voice Answer records and listens with, on this computer only (each "
        "computer keeps its own), for every note type; a note type's page sets it for this "
        "computer too.\n"
        "• System default: the one your system's sound settings pick.\n"
        "• Example: with a Bluetooth headset on a Mac, pick the Mac's built-in microphone; the "
        "headset then keeps playing in full quality instead of switching to call mode.\n"
        "• Anki's own recorder always uses the system default, so with another microphone "
        "picked Omnia records through Qt instead. One that is not connected is replaced by the "
        "system default.\n"
        "• Check level…: shows whether the microphone sends sound at all; a Bluetooth headset "
        "another device holds sends none.",
        "Micro mà Voice Answer dùng để ghi âm và lắng nghe, chỉ trên máy tính này (mỗi máy giữ "
        "lựa chọn riêng), cho mọi note type; trang của một note type cũng đặt nó cho máy tính "
        "này.\n"
        "• Mặc định của hệ thống: micro mà cài đặt âm thanh của hệ thống chọn.\n"
        "• Ví dụ: dùng tai nghe Bluetooth trên Mac, hãy chọn micro có sẵn của Mac; tai nghe sẽ "
        "giữ chất lượng âm thanh đầy đủ thay vì chuyển sang chế độ gọi.\n"
        "• Trình ghi âm của Anki luôn dùng micro mặc định, nên khi chọn micro khác Omnia sẽ ghi "
        "âm qua Qt. Micro chưa được cắm sẽ được thay bằng micro mặc định.\n"
        "• Kiểm tra mức âm…: cho biết micro có gửi âm thanh hay không; tai nghe Bluetooth "
        "đang bị thiết bị khác giữ sẽ không gửi gì.",
    ),
)
NOISE_HANDLING = Field(
    STANDARD,
    per_note_type=True,
    title=Text("Noise handling", "Xử lý tiếng ồn"),
    choices=NOISE_MODES,
    choice_labels={mode: ACTIVITIES[mode].label for mode in NOISE_MODES},
    choice_unavailable=ACTIVITIES.unavailable,
    section=LISTENING,
    description=Text(
        "How a voice is told apart from background noise while it listens; it may differ per "
        "note type.\n"
        "• Standard: loudness alone, set by Sensitivity (as before).\n"
        "• Robust: also checks that the sound is voice-like and changing, so a constant noise "
        "cannot keep a listen open. Example: you answer, then a fan keeps humming; the answer "
        "still ends after your pause.\n"
        "• Neural: a voice-activity model on your endpoint decides (greyed until omnia-infer "
        "offers one).",
        "Cách phân biệt giọng nói với tiếng ồn xung quanh khi đang nghe; có thể khác nhau "
        "theo từng note type.\n"
        "• Tiêu chuẩn: chỉ dựa vào độ to, chỉnh bằng Độ nhạy (như trước).\n"
        "• Chống ồn: kiểm tra thêm âm thanh có giống giọng nói và có thay đổi không, nên một "
        "tiếng ồn đều đều không giữ cho việc nghe mãi mở. Ví dụ: bạn trả lời xong, quạt vẫn kêu "
        "đều; câu trả lời vẫn kết thúc sau khi bạn ngừng nói.\n"
        "• Mô hình AI: một model nhận biết giọng nói trên endpoint của bạn quyết định (bị làm "
        "mờ cho tới khi omnia-infer có model đó).",
    ),
)
VOICE_STRICTNESS = Field(
    MEDIUM,
    per_note_type=True,
    title=Text("Voice strictness", "Độ khắt khe với giọng nói"),
    choices=STRICTNESSES,
    choice_labels=STRICTNESS_LABELS,
    section=LISTENING,
    requires=_ROBUST,
    description=Text(
        "How voice-like a sound must be to count as your voice, with Robust.\n"
        "• Low: a soft or flat voice still counts; only an obvious noise is ignored.\n"
        "• High: for a noisy room; a long held “ummm” may end your answer.\n"
        "• Example: a quiet office, Low; next to a loud fan or air conditioner, High.",
        "Âm thanh phải giống giọng nói tới mức nào thì mới được tính là giọng của bạn, khi "
        "dùng Chống ồn.\n"
        "• Thấp: giọng nhỏ hoặc đều đều vẫn được tính; chỉ bỏ qua tiếng ồn rõ ràng.\n"
        "• Cao: cho phòng ồn; một tiếng “ừmmm” kéo dài có thể làm kết thúc câu trả lời.\n"
        "• Ví dụ: văn phòng yên tĩnh, chọn Thấp; cạnh quạt hoặc máy lạnh kêu to, chọn Cao.",
    ),
)
VAD_MODEL = Field(
    "",
    title=Text("Voice-activity model", "Model nhận biết giọng nói"),
    renders_as="model_source",
    model_kind="vad",
    provider_key="vad_provider",
    mode_key="vad_mode",
    section=LISTENING,
    requires=_NEURAL,
    description=Text(
        "The model that tells speech from noise, with Neural: one of your endpoints and one of "
        "its voice-activity models, picked like the speech model. Example: omnia-infer on this "
        "computer, then its voice-activity model.",
        "Model phân biệt giọng nói với tiếng ồn, khi dùng Mô hình AI: một endpoint của bạn và "
        "một model nhận biết giọng nói của nó, chọn giống như model giọng nói. Ví dụ: "
        "omnia-infer trên máy tính này, rồi model nhận biết giọng nói của nó.",
    ),
)
#: The other halves of the model choice above (its endpoint, and where it runs it).
VAD_PROVIDER = Field("")
VAD_MODE = Field("")
SPEECH_THRESHOLD_FIELD = Field(
    SPEECH_THRESHOLD,
    per_note_type=True,
    ge=0.1,
    le=0.9,
    step=0.05,
    title=Text("Speech threshold", "Ngưỡng giọng nói"),
    format="percent",
    section=LISTENING,
    requires=_NEURAL,
    description=Text(
        "How sure the model must be that a sound is speech before it counts. Raise it if a "
        "noise keeps a listen open; lower it if quiet words are missed. Example: 50% to start "
        "with, 70% in a noisy room.",
        "Model phải chắc tới mức nào rằng một âm thanh là giọng nói thì mới tính. Tăng lên nếu "
        "tiếng ồn giữ cho việc nghe mãi mở; giảm xuống nếu bị bỏ sót từ nói nhỏ. Ví dụ: 50% để "
        "bắt đầu, 70% trong phòng ồn.",
    ),
)
