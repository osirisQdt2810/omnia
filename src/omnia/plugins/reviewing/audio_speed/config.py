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
from omnia.core.language.i18n import Help, Text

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
        title=Text("Question side speed", "Tốc độ mặt câu hỏi"),
        format="multiplier",
        section=_SPEED,
        description=Help(
            what=Text(
                "Playback speed for audio on the FRONT (question) side, as a "
                "multiplier (1.0 = normal).",
                "Tốc độ phát âm thanh ở mặt TRƯỚC (câu hỏi), dạng hệ số nhân (1.0 = "
                "bình thường).",
            ),
            why=Text(
                "Slow a fast speaker down, or speed up audio you already know.",
                "Làm chậm người nói nhanh, hoặc tăng tốc đoạn âm thanh bạn đã quen.",
            ),
            example=Text(
                "0.8×: a 5-second clip plays in about 6 seconds.",
                "0.8×: một đoạn 5 giây phát trong khoảng 6 giây.",
            ),
            details=(
                Text(
                    "Applies to [sound:] clips AND to <audio>/<video> elements a "
                    "template plays itself.",
                    "Áp dụng cho đoạn [sound:] VÀ cho phần tử <audio>/<video> mà "
                    "template tự phát.",
                ),
                Text(
                    "Changed live with the shortcuts below; saved back here when "
                    "'Remember' is on.",
                    "Đổi ngay bằng các phím tắt bên dưới; được lưu lại ở đây khi bật "
                    "'Nhớ tốc độ'.",
                ),
            ),
        ),
    )
    answer_rate: float = Field(
        1.0,
        per_note_type=True,
        ge=0.25,
        le=4.0,
        title=Text("Answer side speed", "Tốc độ mặt đáp án"),
        format="multiplier",
        section=_SPEED,
        description=Help(
            what=Text(
                "Playback speed for audio on the BACK (answer) side.",
                "Tốc độ phát âm thanh ở mặt SAU (đáp án).",
            ),
            why=Text(
                "Separate from the front so a one-word prompt and a full example "
                "sentence can play at the speeds each of them needs.",
                "Tách riêng với mặt trước để một từ gợi ý ngắn và một câu ví dụ đầy "
                "đủ có thể phát ở tốc độ mỗi bên cần.",
            ),
            example=Text(
                "Front 1.0×, back 0.8×: the word at normal speed, the sentence slower.",
                "Mặt trước 1.0×, mặt sau 0.8×: từ ở tốc độ thường, câu chậm hơn.",
            ),
            details=Text(
                "Upgrading from a single-speed version copies your old speed here "
                "once, so both sides keep sounding the way they did.",
                "Khi nâng cấp từ bản chỉ có một tốc độ, tốc độ cũ của bạn được chép "
                "sang đây một lần, nên cả hai mặt vẫn nghe như trước.",
            ),
        ),
    )
    step: float = Field(
        0.1,
        per_note_type=True,
        ge=0.05,
        le=1.0,
        # Its own minimum is a twentieth, which the tenths grid of a float cannot reach.
        step=0.05,
        title=Text("Change per press", "Mức đổi mỗi lần nhấn"),
        section=_SPEED,
        description=Help(
            what=Text(
                "How much each 'speed up' / 'slow down' press changes the rate.",
                "Mỗi lần nhấn 'tăng tốc' / 'giảm tốc' đổi tốc độ bao nhiêu.",
            ),
            why=Text(
                "Small steps fine-tune; big steps jump quickly.",
                "Bước nhỏ để chỉnh tinh; bước lớn để đổi nhanh.",
            ),
            example=Text(
                "0.1: two presses take 1.0× to 1.2×.",
                "0.1: nhấn hai lần đưa 1.0× lên 1.2×.",
            ),
        ),
    )
    min_rate: float = Field(
        0.5,
        per_note_type=True,
        ge=0.25,
        le=4.0,
        title=Text("Slowest the shortcuts go", "Tốc độ chậm nhất của phím tắt"),
        format="multiplier",
        section=_SPEED,
        description=Help(
            what=Text(
                "Slowest speed the shortcuts will go to.",
                "Tốc độ chậm nhất mà phím tắt có thể đưa tới.",
            ),
            why=Text(
                "Keeps a run of presses from slowing audio past what you can use.",
                "Giữ cho nhấn liên tục không làm âm thanh chậm quá mức dùng được.",
            ),
            example=Text(
                "0.5×: further 'slow down' presses stay at half speed.",
                "0.5×: nhấn 'giảm tốc' thêm vẫn giữ ở nửa tốc độ.",
            ),
        ),
    )
    max_rate: float = Field(
        3.0,
        per_note_type=True,
        ge=0.25,
        le=4.0,
        title=Text("Fastest the shortcuts go", "Tốc độ nhanh nhất của phím tắt"),
        format="multiplier",
        section=_SPEED,
        description=Help(
            what=Text(
                "Fastest speed the shortcuts will go to.",
                "Tốc độ nhanh nhất mà phím tắt có thể đưa tới.",
            ),
            why=Text(
                "Keeps a run of presses from speeding audio past what you can follow.",
                "Giữ cho nhấn liên tục không làm âm thanh nhanh quá mức nghe kịp.",
            ),
            example=Text(
                "3.0×: further 'speed up' presses stay at three times.",
                "3.0×: nhấn 'tăng tốc' thêm vẫn giữ ở ba lần.",
            ),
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
        per_note_type=True,
        title=Text("Remember the chosen speed", "Nhớ tốc độ đã chọn"),
        section=_BEHAVIOUR,
        description=Help(
            what=Text(
                "Keep the chosen speed across sessions and sync it with your "
                "collection.",
                "Giữ tốc độ đã chọn qua các phiên học và đồng bộ nó cùng bộ sưu tập "
                "của bạn.",
            ),
            why=Text(
                "A speed you chose once stays your speed, on every device.",
                "Tốc độ bạn đã chọn một lần vẫn là tốc độ của bạn, trên mọi thiết bị.",
            ),
            watch_out=Text(
                "Off = every Anki launch starts at the speeds set here; a shortcut "
                "changes them for that session only.",
                "Tắt = mỗi lần mở Anki đều bắt đầu ở tốc độ đặt tại đây; phím tắt chỉ "
                "đổi tốc độ trong phiên đó.",
            ),
        ),
    )
    show_tooltip: bool = Field(
        True,
        per_note_type=True,
        title=Text("Show the new speed", "Hiện tốc độ mới"),
        section=_BEHAVIOUR,
        description=Help(
            what=Text(
                "Flash the new speed in Anki's tooltip each time a shortcut changes "
                "it.",
                "Hiện nhanh tốc độ mới trong tooltip của Anki mỗi khi phím tắt đổi nó.",
            ),
            why=Text(
                "You know the speed you landed on without opening the settings.",
                "Bạn biết tốc độ hiện tại mà không cần mở cài đặt.",
            ),
        ),
    )
    speed_up_shortcut: str = Field(
        "]",
        title=Text("Speed up shortcut", "Phím tăng tốc"),
        section=_SHORTCUTS,
        renders_as="shortcut",
        description=Help(
            what=Text(
                "Keyboard shortcut to speed BOTH sides up. Press Change…, then the "
                "keys.",
                "Phím tắt để tăng tốc CẢ HAI mặt. Nhấn Đổi…, rồi nhấn tổ hợp phím.",
            ),
            why=Text(
                "Change the speed during review without leaving the card.",
                "Đổi tốc độ trong lúc ôn mà không rời thẻ.",
            ),
            details=Text(
                "Both sides move by one step each, so a difference you set between "
                "them is kept.",
                "Mỗi mặt tăng một bước, nên chênh lệch bạn đặt giữa hai mặt được giữ "
                "nguyên.",
            ),
        ),
    )
    slow_down_shortcut: str = Field(
        "[",
        title=Text("Slow down shortcut", "Phím giảm tốc"),
        section=_SHORTCUTS,
        renders_as="shortcut",
        description=Help(
            what=Text(
                "Keyboard shortcut to slow BOTH sides down.",
                "Phím tắt để giảm tốc CẢ HAI mặt.",
            ),
            why=Text(
                "Slow a hard clip down during review, one step per press.",
                "Làm chậm một đoạn khó trong lúc ôn, mỗi lần nhấn một bước.",
            ),
        ),
    )
    reset_shortcut: str = Field(
        "Ctrl+]",
        title=Text("Reset speed shortcut", "Phím đặt lại tốc độ"),
        section=_SHORTCUTS,
        renders_as="shortcut",
        description=Help(
            what=Text(
                "Keyboard shortcut to return both sides to 1.0×.",
                "Phím tắt để đưa cả hai mặt về 1.0×.",
            ),
            why=Text(
                "One press back to normal speed after any number of changes.",
                "Một lần nhấn để về tốc độ thường sau bao nhiêu lần đổi.",
            ),
        ),
    )
    question_up_shortcut: str = Field(
        "Alt+]",
        title=Text("Question up shortcut", "Phím tăng tốc mặt trước"),
        section=_SHORTCUTS,
        renders_as="shortcut",
        description=Help(
            what=Text(
                "Speed up the FRONT side only.",
                "Chỉ tăng tốc mặt TRƯỚC.",
            ),
            why=Text(
                "Tune the question's audio without touching the answer's.",
                "Chỉnh âm thanh câu hỏi mà không đụng tới âm thanh đáp án.",
            ),
            watch_out=Text(
                "Change it if your keyboard layout does not deliver this combination "
                "— the plain ] and [ are unaffected either way.",
                "Hãy đổi nếu bố cục bàn phím của bạn không gõ được tổ hợp này — hai "
                "phím ] và [ thường vẫn không bị ảnh hưởng.",
            ),
        ),
    )
    question_down_shortcut: str = Field(
        "Alt+[",
        title=Text("Question down shortcut", "Phím giảm tốc mặt trước"),
        section=_SHORTCUTS,
        renders_as="shortcut",
        description=Help(
            what=Text(
                "Slow down the FRONT side only.",
                "Chỉ giảm tốc mặt TRƯỚC.",
            ),
            why=Text(
                "Slow the question's audio without touching the answer's.",
                "Làm chậm âm thanh câu hỏi mà không đụng tới âm thanh đáp án.",
            ),
        ),
    )
    answer_up_shortcut: str = Field(
        "Shift+]",
        title=Text("Answer up shortcut", "Phím tăng tốc mặt sau"),
        section=_SHORTCUTS,
        renders_as="shortcut",
        description=Help(
            what=Text(
                "Speed up the BACK side only.",
                "Chỉ tăng tốc mặt SAU.",
            ),
            why=Text(
                "Tune the answer's audio without touching the question's.",
                "Chỉnh âm thanh đáp án mà không đụng tới âm thanh câu hỏi.",
            ),
        ),
    )
    answer_down_shortcut: str = Field(
        "Shift+[",
        title=Text("Answer down shortcut", "Phím giảm tốc mặt sau"),
        section=_SHORTCUTS,
        renders_as="shortcut",
        description=Help(
            what=Text(
                "Slow down the BACK side only.",
                "Chỉ giảm tốc mặt SAU.",
            ),
            why=Text(
                "Slow the answer's audio without touching the question's.",
                "Làm chậm âm thanh đáp án mà không đụng tới âm thanh câu hỏi.",
            ),
        ),
    )
