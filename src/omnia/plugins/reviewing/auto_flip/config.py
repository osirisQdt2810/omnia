"""Auto-flip settings model (the plugin's own Pydantic v1 config).

Co-located with the plugin so the feature owns its schema; the generic settings form is
derived from it via :func:`omnia.core.components.config.schema.schema_from_model`. Field descriptions
become GUI tooltips and ``ge``/``le`` bounds drive the numeric widgets. The ``per_deck``
override map is edited by the bespoke deck-options dialog, not the generic form, so it is
skipped by the schema deriver.
"""

from __future__ import annotations

from typing import ClassVar

from pydantic import Field

from omnia.core.components.config.base import PersistedModel
from omnia.core.language.i18n import Text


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


_SECONDS = Text("s", "giây")
_TIMING = Text("Timing", "Thời gian")
_WAITING = Text("While waiting", "Trong khi chờ")


class AutoFlipSettings(PersistedModel):
    """Settings for the auto-flip feature."""

    AUTO: ClassVar[str] = "auto"
    SEMI_AUTO: ClassVar[str] = "semi_auto"

    # A plain ``str`` with ``choices`` rather than a ``Literal`` (ADR-010): a value saved by a
    # newer build must not make an older one refuse the whole section. Anything unknown flips
    # both sides, as before this setting existed.
    mode: str = Field(
        AUTO,
        per_note_type=True,
        title=Text("Mode", "Chế độ"),
        choices=(AUTO, SEMI_AUTO),
        choice_labels={
            AUTO: Text("Auto", "Tự động"),
            SEMI_AUTO: Text("Semi-auto", "Bán tự động"),
        },
        choice_help={
            AUTO: Text(
                "Flips the question, then grades the answer",
                "Tự lật câu hỏi, rồi chấm đáp án",
            ),
            SEMI_AUTO: Text(
                "You flip with Enter or Space; the answer is graded on its timer",
                "Bạn tự lật bằng Enter hoặc Space; đáp án được chấm khi hết giờ",
            ),
        },
        description=Text(
            "Which sides Omnia turns over and grades for you.\n"
            "In Semi-auto the question delay is not used.",
            "Những mặt Omnia tự lật và chấm giúp bạn.\n"
            "Ở chế độ Bán tự động, khoảng chờ ở câu hỏi không được dùng.",
        ),
    )
    delay_question_seconds: float = Field(
        3.0,
        per_note_type=True,
        ge=0,
        le=120,
        title=Text("Question shown for", "Câu hỏi hiện trong"),
        unit=_SECONDS,
        section=_TIMING,
        description=Text(
            "Then the card flips to the answer; 0 flips at once.\n"
            "• A deck's own delays win (the deck's gear menu → Omnia: Auto-Flip…).\n"
            "• Not used in Semi-auto mode, where you flip the question yourself.",
            "Rồi thẻ lật sang đáp án; 0 là lật ngay.\n"
            "• Khoảng chờ riêng của một deck được ưu tiên (menu bánh răng của deck → "
            "Omnia: Auto-Flip…).\n"
            "• Không dùng ở chế độ Bán tự động, khi bạn tự lật câu hỏi.",
        ),
    )
    delay_answer_seconds: float = Field(
        3.0,
        per_note_type=True,
        ge=0,
        le=120,
        title=Text("Answer shown for", "Đáp án hiện trong"),
        unit=_SECONDS,
        section=_TIMING,
        description=Text(
            "Then the card is graded Good; 0 grades at once.\n"
            "• Press Enter first to cancel the pending grade and grade it yourself.",
            "Rồi thẻ được chấm Good; 0 là chấm ngay.\n"
            "• Nhấn Enter trước để hủy lượt chấm đang chờ và tự chấm.",
        ),
    )
    wait_for_audio: bool = Field(
        True,
        title=Text("Wait for the card's audio", "Chờ audio của thẻ"),
        section=_WAITING,
        description=Text(
            "The countdown starts once the side's sound has finished.\n"
            "• Counts both Anki [sound:…] tags and audio the template plays itself via\n"
            "  JS/HTML5 (e.g. a hidden <audio> player fed by play buttons or an autoplay\n"
            "  script).\n"
            "• Off: the countdown starts as soon as the side is shown.\n"
            "• Keeps a card from flipping before you have heard it.",
            "Đếm ngược chỉ bắt đầu khi âm thanh của mặt đó đã phát xong.\n"
            "• Tính cả thẻ [sound:…] của Anki lẫn âm thanh template tự phát bằng JS/HTML5\n"
            "  (ví dụ một trình phát <audio> ẩn chạy bằng nút bấm hoặc script tự phát).\n"
            "• Tắt: đếm ngược bắt đầu ngay khi mặt đó hiện ra.\n"
            "• Giúp thẻ không bị lật trước khi bạn kịp nghe.",
        ),
    )
    show_timer: bool = Field(
        True,
        title=Text("Show the countdown ring", "Hiện vòng đếm ngược"),
        section=_WAITING,
        description=Text(
            "A ring in the corner counts down to the next step.\n"
            "• Off: the timer still runs, just without the ring.",
            "Một vòng tròn ở góc đếm ngược tới bước tiếp theo.\n"
            "• Tắt: đồng hồ vẫn chạy, chỉ không hiện vòng.",
        ),
    )
    # deck id (as a string) -> override; empty means "use the global delays everywhere".
    per_deck: dict[str, AutoFlipDeckOverride] = Field(default_factory=dict)

    @property
    def flips_question(self) -> bool:
        """Whether the question side is flipped for you (every mode but semi-auto)."""
        return self.mode != self.SEMI_AUTO
