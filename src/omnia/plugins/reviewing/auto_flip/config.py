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
from omnia.core.language.i18n import Help, Text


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
        title=Text("How cards are flipped", "Cách lật thẻ"),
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
        description=Help(
            what=Text(
                "Which sides Omnia turns over and grades for you.",
                "Những mặt Omnia tự lật và chấm giúp bạn.",
            ),
            why=Text(
                "Auto runs the whole card hands-off; Semi-auto lets you flip the "
                "question yourself.",
                "Tự động chạy cả thẻ mà không cần tay; Bán tự động để bạn tự lật câu "
                "hỏi.",
            ),
            example=Text(
                "Semi-auto: press Enter or Space to flip, then the answer is graded "
                "on its timer.",
                "Bán tự động: nhấn Enter hoặc Space để lật, rồi đáp án được chấm khi "
                "hết giờ.",
            ),
            watch_out=Text(
                "In Semi-auto the question delay is not used.",
                "Ở chế độ Bán tự động, khoảng chờ ở câu hỏi không được dùng.",
            ),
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
        description=Help(
            what=Text(
                "How long the question shows before the card flips to the answer.",
                "Câu hỏi hiện bao lâu trước khi thẻ lật sang đáp án.",
            ),
            why=Text(
                "Time to recall the answer before it is shown.",
                "Thời gian để nhớ lại đáp án trước khi nó hiện ra.",
            ),
            example=Text(
                "3 s: the answer shows three seconds later; 0 flips at once.",
                "3 giây: đáp án hiện sau ba giây; 0 là lật ngay.",
            ),
            details=Text(
                "A deck's own delays win (the deck's gear menu → Omnia: Auto-Flip…).",
                "Khoảng chờ riêng của một deck được ưu tiên (menu bánh răng của deck "
                "→ Omnia: Auto-Flip…).",
            ),
            watch_out=Text(
                "Not used in Semi-auto mode, where you flip the question yourself.",
                "Không dùng ở chế độ Bán tự động, khi bạn tự lật câu hỏi.",
            ),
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
        description=Help(
            what=Text(
                "How long the answer shows before the card is graded Good.",
                "Đáp án hiện bao lâu trước khi thẻ được chấm Good.",
            ),
            why=Text(
                "Time to read the answer, then the next card comes by itself.",
                "Thời gian để đọc đáp án, rồi thẻ tiếp theo tự đến.",
            ),
            example=Text(
                "3 s: graded Good three seconds later; 0 grades at once.",
                "3 giây: chấm Good sau ba giây; 0 là chấm ngay.",
            ),
            details=Text(
                "Press Enter first to cancel the pending grade and grade it yourself.",
                "Nhấn Enter trước để hủy lượt chấm đang chờ và tự chấm.",
            ),
        ),
    )
    wait_for_audio: bool = Field(
        True,
        title=Text("Wait for the card's audio", "Chờ audio của thẻ"),
        section=_WAITING,
        description=Help(
            what=Text(
                "The countdown starts once the side's sound has finished.",
                "Đếm ngược chỉ bắt đầu khi âm thanh của mặt đó đã phát xong.",
            ),
            why=Text(
                "Keeps a card from flipping before you have heard it.",
                "Giúp thẻ không bị lật trước khi bạn kịp nghe.",
            ),
            details=Text(
                "Counts Anki [sound:…] tags and audio the template plays itself via "
                "JS/HTML5 (e.g. a hidden <audio> player fed by play buttons or an "
                "autoplay script).",
                "Tính cả thẻ [sound:…] của Anki lẫn âm thanh template tự phát bằng "
                "JS/HTML5 (ví dụ một trình phát <audio> ẩn chạy bằng nút bấm hoặc "
                "script tự phát).",
            ),
            watch_out=Text(
                "Off: the countdown starts as soon as the side is shown.",
                "Tắt: đếm ngược bắt đầu ngay khi mặt đó hiện ra.",
            ),
        ),
    )
    show_timer: bool = Field(
        True,
        title=Text("Show the countdown ring", "Hiện vòng đếm ngược"),
        section=_WAITING,
        description=Help(
            what=Text(
                "A ring in the corner counts down to the next step.",
                "Một vòng tròn ở góc đếm ngược tới bước tiếp theo.",
            ),
            why=Text(
                "You see how long is left before the card flips or is graded.",
                "Bạn thấy còn bao lâu trước khi thẻ lật hoặc được chấm.",
            ),
            watch_out=Text(
                "Off: the timer still runs, just without the ring.",
                "Tắt: đồng hồ vẫn chạy, chỉ không hiện vòng.",
            ),
        ),
    )
    # deck id (as a string) -> override; empty means "use the global delays everywhere".
    per_deck: dict[str, AutoFlipDeckOverride] = Field(default_factory=dict)

    @property
    def flips_question(self) -> bool:
        """Whether the question side is flipped for you (every mode but semi-auto)."""
        return self.mode != self.SEMI_AUTO
