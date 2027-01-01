"""The settings of what is listened to (under Listening), declared once (pure).

Each field is assigned to its key in Voice Answer's settings model (:class:`~omnia.plugins.
reviewing.voice_answer.config.VoiceAnswerSettings`), just before the Mode row, so the form draws
them in that order while their words live beside the listening they configure.

* **Microphone**: the input every recording and hands-free listen opens (a dropdown of the
  microphones connected now; ``""`` is the system default). It describes THIS computer
  (``per_machine=True``): stored in ``machine.toml``, never synced or shared, so the Mac's
  built-in microphone is not asked for on the Windows PC; the same on every note type. Its
  **Check level…** button opens a level check of the microphone on screen (ADR-117).
* **Bluetooth headset**, right under it: what is done when that microphone and the speakers are
  one Bluetooth headset, which switches to its call profile whenever its microphone opens
  (``[ Wait for the switch | Keep the mic open ]``, :data:`HEADSET_MODES`; the session it runs
  is ``reviewer.headset``). Wait for the switch, the default, waits on its own until the headset
  is back, with nothing to set, and does nothing when there is no shared headset or no switch;
  any other stored value (an earlier ``off``) reads as it. This computer's too, like the
  microphone. Its muted line (:class:`HeadsetLine`) says whether the
  two are one headset now, read each time the form is drawn.
* **Noise handling**: how a voice is told from noise (tabs ``[ Standard | Robust | AI ]``,
  :data:`~omnia.core.intelligence.speech.listening.NOISE_MODES`), with the rows of its tab below
  it: Robust's Voice strictness; the AI's voice-activity model and Speech threshold. Synced like
  any setting. The mode, the strictness and the threshold may differ per note type and per card
  (a quiet vocabulary deck, a noisy commute deck); the voice-activity model is one choice for
  every note type, as a model is (ADR-090). A value an earlier build kept per machine is moved
  into the feature's own settings once (``ConfigRepository.release_machine_keys``).

* **Listen again at most**: how many listens that heard nothing open again by themselves on a
  card (0: no limit). Per note type.

New keys (ADR-010): an older build ignores them and listens as it always did.

Pure: no ``aqt``/``anki`` imports (the microphones are listed lazily, when the form is drawn).
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Optional

from pydantic import Field

from omnia.core.intelligence.speech.audio.devices import Microphones
from omnia.core.intelligence.speech.audio.headset import HeadsetProbe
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
from omnia.core.language.i18n import Help, Text
from omnia.plugins.reviewing.voice_answer.cards.sections import LISTENING

#: How many times a card listens again by itself after hearing nothing (0: no limit).
LISTEN_AGAIN_TIMES = 3

#: ``answer_side.fields.ON_THE_QUESTION``, which cannot be imported from here (it imports this).
_ON_THE_QUESTION = "mode=question"
_ROBUST = f"noise_handling={ROBUST}"
_NEURAL = f"noise_handling={NEURAL}"

#: What the Bluetooth headset row offers: the next audio held after each take until the headset
#: has switched back, or the microphone kept open all session.
HEADSET_WAIT = "wait"
HEADSET_KEEP_OPEN = "keep_open"
HEADSET_MODES = (HEADSET_WAIT, HEADSET_KEEP_OPEN)
#: The line under the Bluetooth headset row, one headset (by its name) or two devices.
_ONE_HEADSET = Text(
    "Your microphone and speakers are the same Bluetooth headset: {name}",
    "Micro và loa của bạn là cùng một tai nghe Bluetooth: {name}",
)
_TWO_DEVICES = Text(
    "Your microphone and speakers are different devices — nothing to do",
    "Micro và loa của bạn là hai thiết bị khác nhau — không cần làm gì",
)


class HeadsetLine:
    """The line under the Bluetooth headset row (its ``status_from``): whether the microphone
    the form shows and this computer's speakers are one Bluetooth headset now.

    Args:
        probe: Reads this computer's devices.
    """

    def __init__(self, probe: Optional[HeadsetProbe] = None) -> None:
        self._probe = probe or HeadsetProbe()

    def __call__(self, values: Mapping[str, Any]) -> str:
        """The line for ``values``' microphone (``""``: the devices cannot be read)."""
        name = self._probe.shared(str(values.get("microphone") or ""))
        if name is None:
            return ""
        return _ONE_HEADSET.format(name=name) if name else _TWO_DEVICES


MICROPHONE = Field(
    "",
    per_machine=True,
    title=Text("Microphone", "Micro"),
    choices_from=Microphones.choices,
    choice_labels={"": Text("System default", "Mặc định của hệ thống")},
    action_label=Text("Check level…", "Kiểm tra mức âm…"),
    section=LISTENING,
    description=Help(
        what=Text(
            "The microphone Voice Answer records and listens with, on this computer "
            "only (each computer keeps its own), for every note type.",
            "Micro mà Voice Answer dùng để ghi âm và lắng nghe, chỉ trên máy tính này "
            "(mỗi máy giữ lựa chọn riêng), cho mọi note type.",
        ),
        why=Text(
            "Record with the microphone you want, not just the system's.",
            "Ghi âm bằng micro bạn muốn, không chỉ micro của hệ thống.",
        ),
        example=Text(
            "With a Bluetooth headset on a Mac, pick the Mac's built-in microphone; "
            "the headset then keeps playing in full quality instead of switching to "
            "call mode.",
            "Dùng tai nghe Bluetooth trên Mac, hãy chọn micro có sẵn của Mac; tai "
            "nghe sẽ giữ chất lượng âm thanh đầy đủ thay vì chuyển sang chế độ gọi.",
        ),
        details=(
            Text(
                "System default: the one your system's sound settings pick.",
                "Mặc định của hệ thống: micro mà cài đặt âm thanh của hệ thống chọn.",
            ),
            Text(
                "A note type's page sets it for this computer too.",
                "Trang của một note type cũng đặt nó cho máy tính này.",
            ),
            Text(
                "Check level…: shows whether the microphone sends sound at all; a "
                "Bluetooth headset another device holds sends none.",
                "Kiểm tra mức âm…: cho biết micro có gửi âm thanh hay không; tai nghe "
                "Bluetooth đang bị thiết bị khác giữ sẽ không gửi gì.",
            ),
        ),
        watch_out=Text(
            "A microphone that is not connected is replaced by the system default.",
            "Micro chưa được cắm sẽ được thay bằng micro mặc định của hệ thống.",
        ),
    ),
)
BLUETOOTH_HEADSET = Field(
    HEADSET_WAIT,
    per_machine=True,
    title=Text("Bluetooth headset", "Tai nghe Bluetooth"),
    choices=HEADSET_MODES,
    choice_labels={
        HEADSET_WAIT: Text("Wait for the switch", "Chờ chuyển xong"),
        HEADSET_KEEP_OPEN: Text("Keep the mic open", "Giữ micro mở"),
    },
    section=LISTENING,
    status_from=HeadsetLine(),
    description=Help(
        what=Text(
            "What Voice Answer does when your microphone and speakers are one Bluetooth "
            "headset, on this computer only.",
            "Voice Answer làm gì khi micro và loa của bạn là cùng một tai nghe Bluetooth, "
            "chỉ trên máy tính này.",
        ),
        why=Text(
            "Such a headset switches to call mode when its microphone opens, and back when "
            "it closes; each switch takes a second or more and cuts the start of what plays.",
            "Tai nghe như vậy chuyển sang chế độ gọi khi micro của nó mở, và chuyển lại khi "
            "micro đóng; mỗi lần chuyển mất một giây trở lên và làm mất phần đầu của âm thanh "
            "đang phát.",
        ),
        example=Text(
            "You review away from the desk with the headset on: pick Wait for the switch, "
            "and you hear “Correct” whole.",
            "Bạn ôn xa bàn làm việc, đeo tai nghe: chọn Chờ chuyển xong, và bạn nghe trọn "
            "“Correct”.",
        ),
        details=(
            Text(
                "Wait for the switch (the default): after each answer, the next audio (the "
                "verdict, the card's own audio, the items said aloud) waits on its own until "
                "the headset has switched back, and plays at once when it has; when it did "
                "not switch, nothing waits.",
                "Chờ chuyển xong (mặc định): sau mỗi câu trả lời, âm thanh tiếp theo (kết "
                "quả, audio của thẻ, các mục được đọc) tự chờ tới khi tai nghe đã chuyển lại, "
                "rồi phát ngay; nếu tai nghe không chuyển, không có gì phải chờ.",
            ),
            Text(
                "Keep the mic open: the microphone stays open from the first card to the end "
                "of the review, so the headset never switches back; it sounds like a phone "
                "call all the while.",
                "Giữ micro mở: micro mở từ thẻ đầu tiên tới hết lượt ôn, nên tai nghe không "
                "chuyển lại; âm thanh nghe như cuộc gọi suốt thời gian đó.",
            ),
        ),
        watch_out=Text(
            "It acts only when the microphone and the speakers are the same Bluetooth "
            "headset, as the line under it says; otherwise nothing waits, whichever you "
            "pick.",
            "Nó chỉ có tác dụng khi micro và loa là cùng một tai nghe Bluetooth, như dòng "
            "bên dưới cho biết; nếu không, không có gì phải chờ, dù bạn chọn gì.",
        ),
    ),
)
NOISE_HANDLING = Field(
    STANDARD,
    per_note_type=True,
    title=Text("How noise is handled", "Cách xử lý tiếng ồn"),
    choices=NOISE_MODES,
    choice_labels={mode: ACTIVITIES[mode].label for mode in NOISE_MODES},
    # Tabs, with a line saying what the picked one does.
    segmented=True,
    choice_help={
        STANDARD: Text(
            "By loudness alone, set by Sensitivity.",
            "Chỉ dựa vào độ to, chỉnh bằng Độ nhạy.",
        ),
        ROBUST: Text(
            "Also checks that the sound is voice-like and changing, so a fan or a hiss does "
            "not count.",
            "Kiểm tra thêm âm thanh có giống giọng nói và có thay đổi không, nên tiếng quạt hay "
            "tiếng rè không được tính.",
        ),
        NEURAL: Text(
            "A small AI model tells speech from any other sound: a breath, a chair, chewing. "
            "Needs omnia-infer running with the model Silero VAD (2 MB), best on this "
            "computer: a server elsewhere adds delay. Without it, Omnia listens as Robust.",
            "Một model AI nhỏ phân biệt lời nói với mọi âm thanh khác: hơi thở, tiếng ghế, "
            "tiếng nhai. Cần omnia-infer đang chạy và có model Silero VAD (2 MB), tốt nhất là "
            "trên máy tính này: server ở nơi khác làm tăng độ trễ. Khi không có, Omnia nghe "
            "như Chống ồn.",
        ),
    },
    section=LISTENING,
    description=Help(
        what=Text(
            "How a voice is told apart from background noise while it listens; it may "
            "differ per note type.",
            "Cách phân biệt giọng nói với tiếng ồn xung quanh khi đang nghe; có thể "
            "khác nhau theo từng note type.",
        ),
        why=Text(
            "A noise must not keep a listen open after you stop.",
            "Tiếng ồn không được giữ cho việc nghe mãi mở sau khi bạn ngừng nói.",
        ),
        example=Text(
            "Robust: you answer, then a fan keeps humming; the answer still ends "
            "after your pause.",
            "Chống ồn: bạn trả lời xong, quạt vẫn kêu đều; câu trả lời vẫn kết thúc "
            "sau khi bạn ngừng nói.",
        ),
        details=(
            Text(
                "Standard: loudness alone, set by Sensitivity (as before).",
                "Tiêu chuẩn: chỉ dựa vào độ to, chỉnh bằng Độ nhạy (như trước).",
            ),
            Text(
                "Robust: also checks that the sound is voice-like and changing, so a "
                "constant noise cannot keep a listen open.",
                "Chống ồn: kiểm tra thêm âm thanh có giống giọng nói và có thay đổi "
                "không, nên một tiếng ồn đều đều không giữ cho việc nghe mãi mở.",
            ),
            Text(
                "AI: a model that knows what speech sounds like decides. If it cannot be "
                "asked, that listen goes on as Robust, and your answer's panel says why.",
                "AI: một model biết lời nói nghe như thế nào sẽ quyết định. Nếu không hỏi được "
                "nó, lượt nghe đó tiếp tục như Chống ồn, và khung câu trả lời cho biết lý do.",
            ),
        ),
    ),
)
VOICE_STRICTNESS = Field(
    MEDIUM,
    per_note_type=True,
    title=Text("How strict the voice check is", "Độ khắt khe với giọng nói"),
    choices=STRICTNESSES,
    choice_labels=STRICTNESS_LABELS,
    section=LISTENING,
    requires=_ROBUST,
    description=Help(
        what=Text(
            "How voice-like a sound must be to count as your voice, with Robust.",
            "Âm thanh phải giống giọng nói tới mức nào thì mới được tính là giọng của "
            "bạn, khi dùng Chống ồn.",
        ),
        why=Text(
            "Match it to the room: strict in noise, gentle in quiet.",
            "Chỉnh theo phòng: khắt khe khi ồn, nhẹ nhàng khi yên tĩnh.",
        ),
        example=Text(
            "A quiet office, Low; next to a loud fan or air conditioner, High.",
            "Văn phòng yên tĩnh, chọn Thấp; cạnh quạt hoặc máy lạnh kêu to, chọn Cao.",
        ),
        details=Text(
            "Low: a soft or flat voice still counts; only an obvious noise is ignored.",
            "Thấp: giọng nhỏ hoặc đều đều vẫn được tính; chỉ bỏ qua tiếng ồn rõ ràng.",
        ),
        watch_out=Text(
            "High: for a noisy room; a long held “ummm” may end your answer.",
            "Cao: cho phòng ồn; một tiếng “ừmmm” kéo dài có thể làm kết thúc câu trả "
            "lời.",
        ),
    ),
)
VAD_MODEL = Field(
    "",
    title=Text("Model that detects speech", "Model nhận biết giọng nói"),
    renders_as="model_source",
    model_kind="vad",
    provider_key="vad_provider",
    mode_key="vad_mode",
    offers_default=True,
    action_label=Text("Download a model…", "Tải model…"),
    section=LISTENING,
    requires=_NEURAL,
    description=Help(
        what=Text(
            "The model that tells speech from noise, with AI: one of your endpoints and "
            "one of its voice-activity models, for every note type.",
            "Model phân biệt giọng nói với tiếng ồn, khi dùng AI: một endpoint của bạn và "
            "một model nhận biết giọng nói của nó, cho mọi note type.",
        ),
        why=Text(
            "A trained model tells a voice from noise better than loudness can.",
            "Một model đã được huấn luyện phân biệt giọng nói với tiếng ồn tốt hơn "
            "chỉ dựa vào độ to.",
        ),
        example=Text(
            "omnia-infer on this computer, then its voice-activity model.",
            "omnia-infer trên máy tính này, rồi model nhận biết giọng nói của nó.",
        ),
        details=(
            Text(
                "Omnia's default: the one on your endpoint's card, the omnia-infer on this "
                "computer first.",
                "Mặc định của Omnia: model trên thẻ endpoint của bạn, ưu tiên omnia-infer "
                "trên máy tính này.",
            ),
            Text(
                "Download a model…: opens AI settings → 🔑 Keys; on your omnia-infer's card, "
                "open Voice-activity model and download Silero VAD.",
                "Tải model…: mở Cài đặt AI → 🔑 Key; trên thẻ omnia-infer của bạn, mở Model "
                "nhận biết giọng nói rồi tải Silero VAD.",
            ),
        ),
        watch_out=Text(
            "On a server elsewhere, every sound travels there and back before it counts: "
            "the start and the end of your answer are noticed later.",
            "Với server ở nơi khác, mỗi âm thanh phải đi và về trước khi được tính: Omnia nhận "
            "ra lúc bạn bắt đầu và ngừng nói chậm hơn.",
        ),
    ),
)
#: The other halves of the model choice above (its endpoint, and where it runs it).
VAD_PROVIDER = Field("")
VAD_MODE = Field("")
#: This note type's or card's own voice-activity model, in place of the row above (ADR-115).
OWN_VAD_MODEL = Field(
    "",
    per_note_type=True,
    scoped_only=True,
    stands_in_for="vad_model",
    title=Text("Model that detects speech", "Model nhận biết giọng nói"),
    renders_as="model_source",
    model_kind="vad",
    provider_key="own_vad_provider",
    mode_key="own_vad_mode",
    offers_default=True,
    action_label=Text("Download a model…", "Tải model…"),
    section=LISTENING,
    requires=_NEURAL,
    description=Help(
        what=Text(
            "The model that tells speech from noise, with AI, on this note type (or card).",
            "Model phân biệt giọng nói với tiếng ồn, khi dùng AI, ở note type (hoặc thẻ) này.",
        ),
        why=Text(
            "A note type can listen with its own model.",
            "Một note type có thể nghe bằng model riêng của nó.",
        ),
        details=Text(
            "“Same as every note type” uses the one on Voice Answer's own page.",
            "“Như mọi note type” dùng model ở trang chung của Voice Answer.",
        ),
    ),
)
OWN_VAD_PROVIDER = Field("", per_note_type=True, scoped_only=True)
OWN_VAD_MODE = Field("", per_note_type=True, scoped_only=True)
SPEECH_THRESHOLD_FIELD = Field(
    SPEECH_THRESHOLD,
    per_note_type=True,
    ge=0.1,
    le=0.9,
    step=0.05,
    title=Text("How sure speech must be", "Ngưỡng nhận là giọng nói"),
    format="percent",
    section=LISTENING,
    requires=_NEURAL,
    description=Help(
        what=Text(
            "How sure the model must be that a sound is speech before it counts.",
            "Model phải chắc tới mức nào rằng một âm thanh là giọng nói thì mới tính.",
        ),
        why=Text(
            "Raise it if a noise keeps a listen open; lower it if quiet words are "
            "missed.",
            "Tăng lên nếu tiếng ồn giữ cho việc nghe mãi mở; giảm xuống nếu bị bỏ sót "
            "từ nói nhỏ.",
        ),
        example=Text(
            "50% to start with, 70% in a noisy room.",
            "50% để bắt đầu, 70% trong phòng ồn.",
        ),
    ),
)
LISTEN_AGAIN_TIMES_FIELD = Field(
    LISTEN_AGAIN_TIMES,
    per_note_type=True,
    ge=0,
    le=20,
    title=Text("Listen again at most", "Số lần nghe lại tối đa"),
    unit=Text("times", "lần"),
    off_label=Text("No limit", "Không giới hạn"),
    on_value=LISTEN_AGAIN_TIMES,
    section=LISTENING,
    requires="listen_again",
    view=_ON_THE_QUESTION,
    description=Help(
        what=Text(
            "How many times a card listens again by itself after hearing nothing; 0 is "
            "no limit.",
            "Một thẻ tự nghe lại bao nhiêu lần sau khi không nghe thấy gì; 0 là không "
            "giới hạn.",
        ),
        why=Text(
            "More time to recall a word, without pressing anything.",
            "Có thêm thời gian nhớ ra từ mà không phải nhấn gì.",
        ),
        watch_out=Text(
            "With no limit, the microphone stays open until you answer, turn the card "
            "over or press Esc.",
            "Khi không giới hạn, micro mở cho tới khi bạn trả lời, lật thẻ hoặc nhấn Esc.",
        ),
    ),
)
