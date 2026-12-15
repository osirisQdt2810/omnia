"""The Pronunciation check's Sounds settings: how it listens and which sounds model hears the
take (pure, ADR-101).

Each field here is assigned to its key in :class:`~..config.VoiceAnswerSettings`, under
Checking. Every key is new (ADR-010): an older build ignores them and checks words as it always
did. ``check_listens_to`` is a plain ``str`` with ``choices``, so a mode a newer build adds still loads
(read as Words). The sounds model has no default until the learner picks one (ADR-075): only an
endpoint of their own serves one.

Pure: no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

from pydantic import Field

from omnia.core.intelligence.speech.pronunciation.modes import DEFAULT_MODE, MODES
from omnia.core.language.i18n import Text

#: The heading the check's settings sit under (the same as the settings' own Checking).
CHECKING = Text("Checking", "Kiểm tra")
#: Shown only when the check listens to sounds.
_IN_SOUNDS = "check_listens_to=sounds"

MODE = Field(
    DEFAULT_MODE,
    title=Text("Pronunciation check listens to", "Kiểm tra phát âm nghe"),
    choices=tuple(MODES),
    choice_labels=MODES.labels(),
    choice_help=MODES.help(),
    section=CHECKING,
    description=Text(
        "• Words: which words the speech model heard.\n"
        "• Sounds: also the sounds of your answer, heard by a sounds model and compared with "
        "the sounds the answer should have (IPA). Needs a sounds model below.",
        "• Từ: model nhận dạng nghe được những từ nào.\n"
        "• Âm: thêm các âm trong câu trả lời của bạn, do một model nghe âm nghe, so với các âm "
        "đáp án nên có (IPA). Cần chọn model nghe âm bên dưới.",
    ),
)
PROVIDER = Field(
    "", title=Text("Sounds provider", "Nhà cung cấp nghe âm"), section=CHECKING
)
# Where an endpoint runs the sounds model (``cpu``/``gpu``; "" not said), ADR-067.
RUNS_ON = Field("", title=Text("Sounds mode", "Chế độ nghe âm"), section=CHECKING)
MODEL = Field(
    "",
    title=Text("Sounds model", "Model nghe âm"),
    renders_as="model_source",
    model_kind="phonemes",
    provider_key="sounds_provider",
    mode_key="sounds_mode",
    section=CHECKING,
    requires=_IN_SOUNDS,
    description=Text(
        "The model that hears your sounds: one installed on one of your own endpoints that "
        "hears sounds rather than words (AI settings → 🔑 Keys → your server's card).",
        "Model nghe các âm của bạn: một model đã cài trên một endpoint của riêng bạn, nghe âm "
        "thay vì nghe từ (Cài đặt AI → 🔑 Key → thẻ server của bạn).",
    ),
)
