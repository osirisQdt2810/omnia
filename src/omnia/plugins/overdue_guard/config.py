"""Overdue-guard settings model (the plugin's own Pydantic v1 config).

Co-located with the plugin; the generic settings form is derived from it via
:func:`omnia.core.config.schema.schema_from_model`. Field descriptions become GUI tooltips
and ``ge``/``le`` bounds drive the numeric widgets.
"""

from __future__ import annotations

from pydantic import Field

from omnia.core.config.base import PersistedModel
from omnia.core.i18n import Text


class OverdueGuardSettings(PersistedModel):
    """Settings for the overdue guard."""

    ratio: float = Field(
        0.8,
        ge=0.0,
        le=10.0,
        title=Text("Overdue Ratio", "Tỉ lệ quá hạn"),
        description=Text(
            "When you answer an OVERDUE card, Overdue Guard caps the grade down to Hard "
            "(or Again) — so a card you forgot for a long time can't jump to a big interval "
            "just because you pressed Good/Easy. It only ever lowers a grade.\n\n"
            "This value sets how late counts as 'overdue': overdue when "
            "days-late ÷ the card's current interval ≥ this.\n"
            "• 1.0 = a full interval late (a 10-day card ≥ 10 days late)\n"
            "• 0.8 = 80% of the interval late (a 10-day card ≥ 8 days late)\n"
            "• Higher = triggers less often (more lenient); lower = stricter.",
            "Khi bạn trả lời một thẻ QUÁ HẠN, Overdue Guard hạ điểm xuống Hard "
            "(hoặc Again) — để thẻ bạn đã quên từ lâu không nhảy lên một interval lớn chỉ vì "
            "bạn nhấn Good/Easy. Nó chỉ hạ điểm, không bao giờ nâng.\n\n"
            "Giá trị này quyết định trễ bao nhiêu thì tính là 'quá hạn': quá hạn khi "
            "số ngày trễ ÷ interval hiện tại của thẻ ≥ giá trị này.\n"
            "• 1.0 = trễ trọn một interval (thẻ 10 ngày trễ ≥ 10 ngày)\n"
            "• 0.8 = trễ 80% interval (thẻ 10 ngày trễ ≥ 8 ngày)\n"
            "• Cao hơn = ít khi kích hoạt (dễ dãi hơn); thấp hơn = chặt hơn.",
        ),
    )
    min_days: int = Field(
        2,
        ge=0,
        le=3650,
        title=Text("Min days", "Số ngày tối thiểu"),
        description=Text(
            "Safety floor in absolute days: a card is never treated as overdue until it is "
            "at least this many days late — regardless of the ratio.\n"
            "• Stops a short-interval card being capped for only a few hours or one "
            "day late.\n\n"
            "Example: min_days = 2 → a 1-day card that is 1 day late is left alone; it is "
            "only capped once it is ≥ 2 days late.",
            "Mức sàn tính bằng số ngày: thẻ không bao giờ bị coi là quá hạn cho tới khi trễ "
            "ít nhất ngần này ngày — bất kể tỉ lệ.\n"
            "• Tránh việc thẻ có interval ngắn bị hạ điểm chỉ vì trễ vài giờ hay một "
            "ngày.\n\n"
            "Ví dụ: min_days = 2 → thẻ 1 ngày trễ 1 ngày được giữ nguyên; nó chỉ bị hạ "
            "điểm khi trễ ≥ 2 ngày.",
        ),
    )
    force_again_after_days: int = Field(
        7,
        ge=0,
        le=3650,
        title=Text("Force overdue as again after days", "Ép Again sau số ngày"),
        description=Text(
            "Escalate to Again for very stale cards.\n"
            "After an overdue card is capped to Hard, if Hard would STILL schedule it more "
            "than this many days out, press Again instead.\n"
            "• A long-forgotten card fully resets into relearning instead of keeping a "
            "multi-day interval.\n"
            "• 0 = never escalate (always cap to Hard, never force Again).\n"
            "• With FSRS, Again records the card as forgotten; nothing here measured that, "
            "so 0 keeps a guess from wiping the card's memory state.",
            "Chuyển hẳn sang Again với thẻ đã để quá lâu.\n"
            "Sau khi thẻ quá hạn bị hạ xuống Hard, nếu Hard VẪN xếp lịch thẻ xa hơn ngần "
            "này ngày, thì chấm Again.\n"
            "• Thẻ đã quên từ lâu sẽ học lại từ đầu (relearning) thay vì giữ một interval "
            "nhiều ngày.\n"
            "• 0 = không bao giờ chuyển (luôn hạ xuống Hard, không bao giờ ép Again).\n"
            "• Với FSRS, Again ghi nhận thẻ là đã quên; ở đây không có gì đo điều đó, "
            "nên 0 giúp một phỏng đoán không xóa trạng thái trí nhớ của thẻ.",
        ),
    )
