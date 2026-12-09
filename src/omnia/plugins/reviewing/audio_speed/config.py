"""Audio-speed settings model (the plugin's own Pydantic v1 config).

Co-located with the plugin so the feature owns its schema; the generic settings form is
derived from it via :func:`omnia.core.components.config.schema.schema_from_model`. Field descriptions
become GUI tooltips and ``ge``/``le`` bounds drive the numeric widgets.

``rate`` is both a setting and live state: the shortcuts change it during review and, with
``remember_rate`` on, write it straight back here so the next session starts where this one
left off. That is deliberate — a speed you chose once is a preference, not a per-session whim,
and it is the thing the third-party add-on this replaces never did.
"""

from __future__ import annotations

from pydantic import Field

from omnia.core.components.config.base import PersistedModel
from omnia.core.language.i18n import Text

# The headings the settings panel groups the fields under, in order.
_SPEED = Text("Speed", "Tốc độ")
_BEHAVIOUR = Text("Behaviour", "Cách hoạt động")
_SHORTCUTS = Text("Shortcuts", "Phím tắt")


class AudioSpeedSettings(PersistedModel):
    """Settings for the audio-speed feature."""

    rate: float = Field(
        1.0,
        per_note_type=True,
        ge=0.25,
        le=4.0,
        title=Text("Rate", "Tốc độ (mặt trước)"),
        format="multiplier",
        section=_SPEED,
        description=Text(
            "Playback speed for audio on the FRONT (question) side, as a multiplier "
            "(1.0 = normal).\n"
            "• Applies to [sound:] clips AND to <audio>/<video> elements a template plays itself.\n"
            "• Changed live with the shortcuts below; saved back here when 'Remember' is on.",
            "Tốc độ phát âm thanh ở mặt TRƯỚC (câu hỏi), dạng hệ số nhân "
            "(1.0 = bình thường).\n"
            "• Áp dụng cho đoạn [sound:] VÀ cho phần tử <audio>/<video> mà template tự phát.\n"
            "• Đổi ngay bằng các phím tắt bên dưới; được lưu lại ở đây khi bật 'Nhớ tốc độ'.",
        ),
    )
    answer_rate: float = Field(
        1.0,
        per_note_type=True,
        ge=0.25,
        le=4.0,
        title=Text("Answer rate", "Tốc độ (mặt sau)"),
        format="multiplier",
        section=_SPEED,
        description=Text(
            "Playback speed for audio on the BACK (answer) side.\n"
            "• Separate from the front so a one-word prompt and a full example sentence can "
            "play at the speeds each of them needs.\n"
            "• Upgrading from a single-speed version copies your old speed here once, so both "
            "sides keep sounding the way they did.",
            "Tốc độ phát âm thanh ở mặt SAU (đáp án).\n"
            "• Tách riêng với mặt trước để một từ gợi ý ngắn và một câu ví dụ đầy đủ có thể "
            "phát ở tốc độ mỗi bên cần.\n"
            "• Khi nâng cấp từ bản chỉ có một tốc độ, tốc độ cũ của bạn được chép sang đây một "
            "lần, nên cả hai mặt vẫn nghe như trước.",
        ),
    )
    step: float = Field(
        0.1,
        ge=0.05,
        le=1.0,
        # Its own minimum is a twentieth, which the tenths grid of a float cannot reach.
        step=0.05,
        title=Text("Step", "Bước"),
        section=_SPEED,
        description=Text(
            "How much each 'speed up' / 'slow down' press changes the rate.",
            "Mỗi lần nhấn 'tăng tốc' / 'giảm tốc' đổi tốc độ bao nhiêu.",
        ),
    )
    min_rate: float = Field(
        0.5,
        ge=0.25,
        le=4.0,
        title=Text("Min rate", "Tốc độ tối thiểu"),
        format="multiplier",
        section=_SPEED,
        description=Text(
            "Slowest speed the shortcuts will go to.",
            "Tốc độ chậm nhất mà phím tắt có thể đưa tới.",
        ),
    )
    max_rate: float = Field(
        3.0,
        ge=0.25,
        le=4.0,
        title=Text("Max rate", "Tốc độ tối đa"),
        format="multiplier",
        section=_SPEED,
        description=Text(
            "Fastest speed the shortcuts will go to.",
            "Tốc độ nhanh nhất mà phím tắt có thể đưa tới.",
        ),
    )
    # NOT cross-validated against min_rate, deliberately. The generic settings form writes what
    # the spinboxes say without parsing it back through this model, so a rejected pair would
    # reach the config file anyway — and from then on the typed read raises, which makes the
    # plugin inert AND stops its own settings panel from opening, because that panel reads the
    # section too. There would be no way back except editing the config by hand. The plugin
    # sorts the pair when it builds its bounds instead; a crossed pair is a harmless typo.

    remember_rate: bool = Field(
        True,
        title=Text("Remember rate", "Nhớ tốc độ"),
        section=_BEHAVIOUR,
        description=Text(
            "Keep the chosen speed across sessions and sync it with your collection.\n"
            "Off = every Anki launch starts at the speeds set here; a shortcut changes them "
            "for that session only.",
            "Giữ tốc độ đã chọn qua các phiên học và đồng bộ nó cùng bộ sưu tập của bạn.\n"
            "Tắt = mỗi lần mở Anki đều bắt đầu ở tốc độ đặt tại đây; phím tắt chỉ đổi tốc "
            "độ trong phiên đó.",
        ),
    )
    show_tooltip: bool = Field(
        True,
        title=Text("Show tooltip", "Hiện thông báo"),
        section=_BEHAVIOUR,
        description=Text(
            "Flash the new speed in Anki's tooltip each time a shortcut changes it.",
            "Hiện nhanh tốc độ mới trong tooltip của Anki mỗi khi phím tắt đổi nó.",
        ),
    )
    speed_up_shortcut: str = Field(
        "]",
        title=Text("Speed up shortcut", "Phím tăng tốc"),
        section=_SHORTCUTS,
        renders_as="shortcut",
        description=Text(
            "Keyboard shortcut to speed BOTH sides up. Press Change…, then the keys.\n"
            "Both sides move by one step each, so a difference you set between them is kept.",
            "Phím tắt để tăng tốc CẢ HAI mặt. Nhấn Đổi…, rồi nhấn tổ hợp phím.\n"
            "Mỗi mặt tăng một bước, nên chênh lệch bạn đặt giữa hai mặt được giữ nguyên.",
        ),
    )
    slow_down_shortcut: str = Field(
        "[",
        title=Text("Slow down shortcut", "Phím giảm tốc"),
        section=_SHORTCUTS,
        renders_as="shortcut",
        description=Text(
            "Keyboard shortcut to slow BOTH sides down.",
            "Phím tắt để giảm tốc CẢ HAI mặt.",
        ),
    )
    reset_shortcut: str = Field(
        "Ctrl+]",
        title=Text("Reset shortcut", "Phím đặt lại"),
        section=_SHORTCUTS,
        renders_as="shortcut",
        description=Text(
            "Keyboard shortcut to return both sides to 1.0×.",
            "Phím tắt để đưa cả hai mặt về 1.0×.",
        ),
    )
    question_up_shortcut: str = Field(
        "Alt+]",
        title=Text("Question up shortcut", "Phím tăng tốc mặt trước"),
        section=_SHORTCUTS,
        renders_as="shortcut",
        description=Text(
            "Speed up the FRONT side only.\n"
            "Change it if your keyboard layout does not deliver this combination — the plain "
            "] and [ are unaffected either way.",
            "Chỉ tăng tốc mặt TRƯỚC.\n"
            "Hãy đổi nếu bố cục bàn phím của bạn không gõ được tổ hợp này — hai phím ] và [ "
            "thường vẫn không bị ảnh hưởng.",
        ),
    )
    question_down_shortcut: str = Field(
        "Alt+[",
        title=Text("Question down shortcut", "Phím giảm tốc mặt trước"),
        section=_SHORTCUTS,
        renders_as="shortcut",
        description=Text(
            "Slow down the FRONT side only.",
            "Chỉ giảm tốc mặt TRƯỚC.",
        ),
    )
    answer_up_shortcut: str = Field(
        "Shift+]",
        title=Text("Answer up shortcut", "Phím tăng tốc mặt sau"),
        section=_SHORTCUTS,
        renders_as="shortcut",
        description=Text(
            "Speed up the BACK side only.",
            "Chỉ tăng tốc mặt SAU.",
        ),
    )
    answer_down_shortcut: str = Field(
        "Shift+[",
        title=Text("Answer down shortcut", "Phím giảm tốc mặt sau"),
        section=_SHORTCUTS,
        renders_as="shortcut",
        description=Text(
            "Slow down the BACK side only.",
            "Chỉ giảm tốc mặt SAU.",
        ),
    )
