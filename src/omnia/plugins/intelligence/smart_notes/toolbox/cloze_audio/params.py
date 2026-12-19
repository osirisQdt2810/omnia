"""What a cloze_audio step is configured with (:class:`ClozeAudioParams`), and its choices."""

from __future__ import annotations

from typing import TYPE_CHECKING

from pydantic import Field

from omnia.core.components.config.base import PersistedModel
from omnia.core.intelligence.providers.tts.registry import tts_providers_with_ext
from omnia.core.language.i18n import Help, Text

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
        title=Text("Field with the sentence", "Field chứa câu"),
        description=Help(
            what=Text(
                "Field holding the sentence to speak.",
                "Field chứa câu cần đọc.",
            ),
            why=Text(
                "This sentence is spoken with the word cut out.",
                "Câu này được đọc với từ bị cắt đi.",
            ),
            watch_out=Text(
                "Blank = the field's first prompt reference, else the note type's "
                "base field.",
                "Để trống = field đầu tiên mà prompt của field này tham chiếu, nếu "
                "không có thì là field gốc của note type.",
            ),
        ),
    )
    word_field: str = Field(
        "",
        title=Text("Field with the word", "Field chứa từ"),
        description=Help(
            what=Text(
                "Field holding the word to hide, used only when the sentence carries "
                "no {{c1::…}} markers.",
                "Field chứa từ cần ẩn, chỉ dùng khi câu không có dấu {{c1::…}}.",
            ),
            why=Text(
                "It tells the tool which word to cut out of the audio.",
                "Nó cho công cụ biết cần cắt từ nào khỏi âm thanh.",
            ),
            watch_out=Text(
                "Blank = the note type's base field.",
                "Để trống = field gốc của note type.",
            ),
        ),
    )
    mode: str = Field(
        MODE_SILENCE,
        title=Text("What replaces the word", "Thứ thay cho từ"),
        description=Help(
            what=Text(
                "Replace the hidden word with silence, or with a beep.",
                "Thay từ bị ẩn bằng khoảng lặng, hoặc bằng tiếng bíp.",
            ),
            why=Text(
                "A beep marks the gap clearly; silence keeps the sentence quiet.",
                "Tiếng bíp đánh dấu rõ chỗ trống; khoảng lặng giữ câu yên tĩnh.",
            ),
        ),
        # Not a Literal: an unrecognised value must stay loadable on an older release (ADR-010)
        # and simply falls back to silence, while the picker still renders a dropdown.
        enum=[MODE_SILENCE, MODE_BEEP],
        # Read by the params form, which would otherwise show the raw config tokens.
        enum_labels=[Text("silence", "khoảng lặng"), Text("beep", "tiếng bíp")],
    )
    beep_hz: int = Field(
        1000,
        title=Text("Beep pitch (Hz)", "Tần số tiếng bíp (Hz)"),
        description=Help(
            what=Text(
                "Beep frequency in Hz (mode = beep).",
                "Tần số tiếng bíp, tính bằng Hz (chế độ = bíp).",
            ),
            why=Text(
                "A higher number is a higher beep.",
                "Số càng cao thì tiếng bíp càng cao.",
            ),
        ),
    )
    beep_gain_db: float = Field(
        -3.0,
        title=Text("Beep loudness (dB)", "Độ lớn tiếng bíp (dB)"),
        description=Help(
            what=Text(
                "Beep loudness relative to full scale, in dB (negative is quieter).",
                "Độ lớn tiếng bíp so với mức tối đa, tính bằng dB (số âm là nhỏ hơn).",
            ),
            why=Text(
                "Keep the beep from drowning out the voice.",
                "Để tiếng bíp không lấn át giọng đọc.",
            ),
        ),
    )
    # A tone as long as the hidden word (0.5–1 s for most words) reads as an alarm, not a
    # placeholder. A short blip centred in the gap marks the hole and leaves the rest of it
    # silent, so the sentence keeps its rhythm. 0 keeps the old whole-gap tone, which is what
    # an older release does with this key anyway (it does not know it).
    beep_ms: float = Field(
        0.0,
        ge=0.0,
        title=Text("Beep length (ms)", "Độ dài tiếng bíp (ms)"),
        description=Help(
            what=Text(
                "Beep length in milliseconds (mode = beep).",
                "Độ dài tiếng bíp, tính bằng mili giây (chế độ = bíp).",
            ),
            why=Text(
                "A shorter beep is centred in the gap and the rest of it stays "
                "silent, so the sentence keeps its rhythm.",
                "Tiếng bíp ngắn hơn sẽ nằm giữa khoảng trống, phần còn lại im lặng, "
                "nên câu giữ được nhịp.",
            ),
            example=Text(
                "250 for a short, soft blip.",
                "250 cho một tiếng bíp ngắn, nhẹ.",
            ),
            watch_out=Text(
                "0 = the whole gap.",
                "0 = cả khoảng trống.",
            ),
        ),
    )
    strategy: str = Field(
        STRATEGY_AUTO,
        title=Text("How the audio is cut", "Cách cắt âm thanh"),
        description=Help(
            what=Text(
                "How to cut the audio.",
                "Cách cắt âm thanh.",
            ),
            why=Text(
                "auto picks by the voice's format, segments is the built-in WAV "
                "splice, sidecar uses the installed audio codec.",
                "auto chọn theo định dạng của giọng, segments là cách ghép WAV có "
                "sẵn, sidecar dùng codec âm thanh đã cài.",
            ),
        ),
        enum=[STRATEGY_AUTO, STRATEGY_SEGMENTS, STRATEGY_SIDECAR],
    )
