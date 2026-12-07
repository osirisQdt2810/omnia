"""Overdue-guard settings model (the plugin's own Pydantic v1 config).

Co-located with the plugin; the generic settings form is derived from it via
:func:`omnia.core.components.config.schema.schema_from_model`. Field descriptions become GUI tooltips
and ``ge``/``le`` bounds drive the numeric widgets.
"""

from __future__ import annotations

from pydantic import Field

from omnia.core.components.config.base import PersistedModel
from omnia.core.language.i18n import Text

_DAYS = Text("days", "ngày")
_OVERDUE = Text("When a card counts as overdue", "Khi nào thẻ tính là quá hạn")
_VERY_LATE = Text("Very late cards", "Thẻ trễ rất lâu")


class OverdueGuardSettings(PersistedModel):
    """Settings for the overdue guard."""

    ratio: float = Field(
        0.8,
        ge=0.0,
        le=10.0,
        title=Text("Late by at least", "Trễ ít nhất"),
        format="multiplier",
        section=_OVERDUE,
        description=Text(
            "Measured against the card's interval: at 0.8×, a 10-day card is overdue from 8 "
            "days late.\n\n"
            "When you answer an OVERDUE card, Overdue Guard caps the grade down to Hard "
            "(or Again), so a card you forgot for a long time cannot jump to a big interval "
            "just because you pressed Good or Easy. It only ever lowers a grade.\n"
            "• Overdue when days late ÷ the card's current interval ≥ this.\n"
            "• 1.0× = a full interval late (a 10-day card ≥ 10 days late).\n"
            "• Higher triggers less often (more lenient); lower is stricter.",
            "Đo theo interval của thẻ: ở 0.8×, thẻ 10 ngày quá hạn khi trễ từ 8 ngày.\n\n"
            "Khi bạn trả lời một thẻ QUÁ HẠN, Overdue Guard hạ điểm xuống Hard "
            "(hoặc Again), để thẻ bạn đã quên từ lâu không nhảy lên một interval lớn chỉ vì "
            "bạn nhấn Good hay Easy. Nó chỉ hạ điểm, không bao giờ nâng.\n"
            "• Quá hạn khi số ngày trễ ÷ interval hiện tại của thẻ ≥ giá trị này.\n"
            "• 1.0× = trễ trọn một interval (thẻ 10 ngày trễ ≥ 10 ngày).\n"
            "• Cao hơn = ít khi kích hoạt (dễ dãi hơn); thấp hơn = chặt hơn.",
        ),
    )
    min_days: int = Field(
        2,
        ge=0,
        le=3650,
        title=Text("And at least", "Và trễ ít nhất"),
        unit=_DAYS,
        section=_OVERDUE,
        description=Text(
            "So a short card a day or two late is left alone.\n\n"
            "A card is never treated as overdue until it is at least this many days late, "
            "whatever the ratio.\n"
            "• Example: 2 → a 1-day card that is 1 day late is left alone; it is only capped "
            "once it is 2 or more days late.",
            "Để thẻ interval ngắn trễ một hai ngày được giữ nguyên.\n\n"
            "Thẻ không bao giờ bị coi là quá hạn cho tới khi trễ ít nhất ngần này ngày, bất "
            "kể tỉ lệ.\n"
            "• Ví dụ: 2 → thẻ 1 ngày trễ 1 ngày được giữ nguyên; nó chỉ bị hạ điểm khi trễ từ "
            "2 ngày.",
        ),
    )
    force_again_after_days: int = Field(
        7,
        ge=0,
        le=3650,
        title=Text("Again when Hard would wait over", "Again khi Hard vẫn chờ quá"),
        unit=_DAYS,
        off_label=Text("Never", "Không bao giờ"),
        section=_VERY_LATE,
        description=Text(
            "Sends a long-forgotten card back to relearning instead of keeping it far out.\n"
            "• After an overdue card is capped to Hard, Again is graded instead if Hard would "
            "still schedule it more than this many days out.\n"
            "• Never: always cap to Hard.\n"
            "• With FSRS, Again records the card as forgotten; nothing here measured that, "
            "so Never keeps a guess from wiping the card's memory state.",
            "Đưa thẻ đã quên từ lâu về học lại (relearning) thay vì giữ ở xa.\n"
            "• Sau khi thẻ quá hạn bị hạ xuống Hard, thẻ được chấm Again nếu Hard vẫn xếp "
            "lịch thẻ xa hơn ngần này ngày.\n"
            "• Không bao giờ: luôn hạ xuống Hard.\n"
            "• Với FSRS, Again ghi nhận thẻ là đã quên; ở đây không có gì đo điều đó, nên "
            "Không bao giờ giúp một phỏng đoán không xóa trạng thái trí nhớ của thẻ.",
        ),
    )
