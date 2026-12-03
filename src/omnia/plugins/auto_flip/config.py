"""Auto-flip settings model (the plugin's own Pydantic v1 config).

Co-located with the plugin so the feature owns its schema; the generic settings form is
derived from it via :func:`omnia.core.config.schema.schema_from_model`. Field descriptions
become GUI tooltips and ``ge``/``le`` bounds drive the numeric widgets. The ``per_deck``
override map is edited by the bespoke deck-options dialog, not the generic form, so it is
skipped by the schema deriver.
"""

from __future__ import annotations

from typing import ClassVar

from pydantic import Field

from omnia.core.config.base import PersistedModel
from omnia.core.i18n import Text


class AutoFlipDeckOverride(PersistedModel):
    """Per-deck auto-flip override (keyed by deck id in :class:`AutoFlipSettings`).

    Mirrors the reference add-on's two-flag deck gate (``use_general`` / ``use_deck``):

    * ``use_global=True`` → the deck has an override row but defers to the global delays
      (the reference's ``use_general``); the per-deck delays below are ignored.
    * ``use_global=False`` + ``enabled=True`` → use this row's delays (``use_deck``).
    * ``enabled=False`` → auto-flip is OFF for this deck (``use_deck=False``), regardless of
      ``use_global``.
    """

    use_global: bool = False
    enabled: bool = True
    delay_question_seconds: float = Field(3.0, ge=0)
    delay_answer_seconds: float = Field(3.0, ge=0)


class AutoFlipSettings(PersistedModel):
    """Settings for the auto-flip feature."""

    AUTO: ClassVar[str] = "auto"
    SEMI_AUTO: ClassVar[str] = "semi_auto"

    # A plain ``str`` with ``choices`` rather than a ``Literal`` (ADR-010): a value saved by a
    # newer build must not make an older one refuse the whole section. Anything unknown flips
    # both sides, as before this setting existed.
    mode: str = Field(
        AUTO,
        title=Text("Mode", "Chế độ"),
        choices=(AUTO, SEMI_AUTO),
        choice_labels={
            AUTO: Text("Auto", "Tự động"),
            SEMI_AUTO: Text("Semi-auto", "Bán tự động"),
        },
        description=Text(
            "Which sides Omnia advances for you.\n"
            "• Auto: the question flips to the answer, then the answer is graded Good.\n"
            "• Semi-auto: you flip the question yourself (Enter or Space); the answer is then\n"
            "  graded Good after the answer delay. The question delay is not used.",
            "Những mặt Omnia tự chuyển giúp bạn.\n"
            "• Tự động: câu hỏi tự lật sang đáp án, rồi đáp án được chấm Good.\n"
            "• Bán tự động: bạn tự lật câu hỏi (Enter hoặc Space); sau khoảng chờ của đáp án,\n"
            "  thẻ được chấm Good. Khoảng chờ ở câu hỏi không được dùng.",
        ),
    )
    delay_question_seconds: float = Field(
        3.0,
        ge=0,
        le=120,
        title=Text("Delay question seconds", "Chờ ở câu hỏi (giây)"),
        description=Text(
            "How long the question side stays up before Omnia auto-flips it to the answer.\n"
            "• In seconds (0 = flip as soon as the question renders).\n"
            "• Per-deck overrides take precedence (deck gear menu → Auto-Flip…).\n"
            "• Not used in Semi-auto mode, where you flip the question yourself.",
            "Mặt câu hỏi hiện bao lâu trước khi Omnia tự lật sang đáp án.\n"
            "• Tính bằng giây (0 = lật ngay khi câu hỏi hiện ra).\n"
            "• Thiết lập riêng của từng deck được ưu tiên (menu bánh răng của deck → "
            "Auto-Flip…).\n"
            "• Không dùng ở chế độ Bán tự động, khi bạn tự lật câu hỏi.",
        ),
    )
    delay_answer_seconds: float = Field(
        3.0,
        ge=0,
        le=120,
        title=Text("Delay answer seconds", "Chờ ở đáp án (giây)"),
        description=Text(
            "How long the answer side stays up before Omnia auto-grades Good and advances.\n"
            "• In seconds (0 = grade as soon as the answer renders).\n"
            "• Press Enter first to cancel the pending auto-grade and take over manually.",
            "Mặt đáp án hiện bao lâu trước khi Omnia tự chấm Good và sang thẻ tiếp.\n"
            "• Tính bằng giây (0 = chấm ngay khi đáp án hiện ra).\n"
            "• Nhấn Enter trước để hủy lượt tự chấm đang chờ và tự làm tiếp.",
        ),
    )
    wait_for_audio: bool = Field(
        True,
        title=Text("Wait for audio", "Chờ âm thanh"),
        description=Text(
            "Wait for the card's audio to finish before starting the countdown.\n"
            "• On: the countdown begins only once all of the side's sounds have played —\n"
            "  both Anki [sound:…] tags and audio the template plays itself via JS/HTML5\n"
            "  (e.g. a hidden <audio> player fed by play buttons or an autoplay script).\n"
            "• Off: the countdown starts as soon as the side is shown.\n"
            "• Keeps a card from flipping before you have heard it.",
            "Chờ âm thanh của thẻ phát xong rồi mới bắt đầu đếm ngược.\n"
            "• Bật: chỉ bắt đầu đếm khi mọi âm thanh của mặt đó đã phát xong —\n"
            "  cả thẻ [sound:…] của Anki lẫn âm thanh template tự phát bằng JS/HTML5\n"
            "  (ví dụ một trình phát <audio> ẩn chạy bằng nút bấm hoặc script tự phát).\n"
            "• Tắt: đếm ngược bắt đầu ngay khi mặt đó hiện ra.\n"
            "• Giúp thẻ không bị lật trước khi bạn kịp nghe.",
        ),
    )
    show_timer: bool = Field(
        True,
        title=Text("Show timer", "Hiện đồng hồ"),
        description=Text(
            "Show the shrinking countdown ring in the corner while a flip/grade is pending.\n"
            "• On: a visual ring counts down to the auto action.\n"
            "• Off: the timer still runs, just without the on-screen ring.",
            "Hiện vòng đếm ngược thu nhỏ dần ở góc khi đang chờ lật/chấm.\n"
            "• Bật: một vòng tròn đếm ngược tới thao tác tự động.\n"
            "• Tắt: đồng hồ vẫn chạy, chỉ không hiện vòng trên màn hình.",
        ),
    )
    # deck id (as a string) -> override; empty means "use the global delays everywhere".
    per_deck: dict[str, AutoFlipDeckOverride] = Field(default_factory=dict)

    @property
    def flips_question(self) -> bool:
        """Whether the question side is flipped for you (every mode but semi-auto)."""
        return self.mode != self.SEMI_AUTO
