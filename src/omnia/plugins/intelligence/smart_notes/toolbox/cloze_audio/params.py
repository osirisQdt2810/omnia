"""What a cloze_audio step is configured with (:class:`ClozeAudioParams`), and its choices."""

from __future__ import annotations

from typing import TYPE_CHECKING

from pydantic import Field

from omnia.core.components.config.base import PersistedModel
from omnia.core.intelligence.providers.tts.registry import tts_providers_with_ext
from omnia.core.language.i18n import Text

if TYPE_CHECKING:

    pass


#: ``mode`` values: replace the answer with nothing, or with a tone.
MODE_SILENCE = "silence"


MODE_BEEP = "beep"


#: ``strategy`` values: pick the codec by the provider's format, or force one.
STRATEGY_AUTO = "auto"


STRATEGY_SEGMENTS = "segments"


STRATEGY_SIDECAR = "sidecar"


def voices_named(ext: str) -> str:
    """Return the TTS providers that return ``ext``, as a comma-separated list for a message.

    Derived from the registry rather than written out, because three user-facing messages name
    these lists and a hand-kept copy is stale the moment a provider is added or renamed — the
    first copy already said "viet-tts" for a provider registered as ``viettts``.
    """
    return ", ".join(tts_providers_with_ext(ext))


class ClozeAudioParams(PersistedModel):
    """The ``cloze_audio`` tool's per-field options.

    A :class:`~omnia.core.components.config.base.PersistedModel` for the same reason
    :class:`~omnia.plugins.intelligence.smart_notes.toolbox.cloze.ClozeParams` is (ADR-010): these
    live in the field row's persisted chain, which syncs to devices on other Omnia releases, and
    an option a newer release added must not turn this tool into an error attempt on an older one.
    """

    source_field: str = Field(
        "",
        title=Text("Source Field", "Field nguồn"),
        description=Text(
            "Field holding the sentence to speak. Blank = the field's first prompt "
            "reference, else the note type's base field.",
            "Field chứa câu cần đọc. Để trống = field đầu tiên mà prompt của field này "
            "tham chiếu, nếu không có thì là field gốc của note type.",
        ),
    )
    word_field: str = Field(
        "",
        title=Text("Word Field", "Field từ"),
        description=Text(
            "Field holding the word to hide, used only when the sentence carries no "
            "{{c1::…}} markers. Blank = the note type's base field.",
            "Field chứa từ cần ẩn, chỉ dùng khi câu không có dấu {{c1::…}}. Để trống = "
            "field gốc của note type.",
        ),
    )
    mode: str = Field(
        MODE_SILENCE,
        title=Text("Mode", "Chế độ"),
        description=Text(
            "Replace the hidden word with silence, or with a beep.",
            "Thay từ bị ẩn bằng khoảng lặng, hoặc bằng tiếng bíp.",
        ),
        # Not a Literal: an unrecognised value must stay loadable on an older release (ADR-010)
        # and simply falls back to silence, while the picker still renders a dropdown.
        enum=[MODE_SILENCE, MODE_BEEP],
        # Read by the params form, which would otherwise show the raw config tokens.
        enum_labels=[Text("silence", "khoảng lặng"), Text("beep", "tiếng bíp")],
    )
    beep_hz: int = Field(
        1000,
        title=Text("Beep Hz", "Tần số bíp (Hz)"),
        description=Text(
            "Beep frequency in Hz (mode = beep).",
            "Tần số tiếng bíp, tính bằng Hz (chế độ = bíp).",
        ),
    )
    beep_gain_db: float = Field(
        -3.0,
        title=Text("Beep Gain Db", "Độ lớn tiếng bíp (dB)"),
        description=Text(
            "Beep loudness relative to full scale, in dB (negative is quieter).",
            "Độ lớn tiếng bíp so với mức tối đa, tính bằng dB (số âm là nhỏ hơn).",
        ),
    )
    # A tone as long as the hidden word (0.5–1 s for most words) reads as an alarm, not a
    # placeholder. A short blip centred in the gap marks the hole and leaves the rest of it
    # silent, so the sentence keeps its rhythm. 0 keeps the old whole-gap tone, which is what
    # an older release does with this key anyway (it does not know it).
    beep_ms: float = Field(
        0.0,
        ge=0.0,
        title=Text("Beep Ms", "Độ dài tiếng bíp (ms)"),
        description=Text(
            "Beep length in milliseconds (mode = beep). 0 = the whole gap. A shorter beep is "
            "centred in the gap and the rest of it stays silent; e.g. 250 for a short, soft blip.",
            "Độ dài tiếng bíp, tính bằng mili giây (chế độ = bíp). 0 = cả khoảng trống. Tiếng "
            "bíp ngắn hơn sẽ nằm giữa khoảng trống, phần còn lại im lặng; ví dụ 250 cho một "
            "tiếng bíp ngắn, nhẹ.",
        ),
    )
    strategy: str = Field(
        STRATEGY_AUTO,
        title=Text("Strategy", "Cách cắt"),
        description=Text(
            "How to cut the audio: auto picks by the voice's format, segments is the "
            "built-in WAV splice, sidecar uses the installed audio codec.",
            "Cách cắt âm thanh: auto chọn theo định dạng của giọng, segments là cách ghép WAV "
            "có sẵn, sidecar dùng codec âm thanh đã cài.",
        ),
        enum=[STRATEGY_AUTO, STRATEGY_SEGMENTS, STRATEGY_SIDECAR],
    )
