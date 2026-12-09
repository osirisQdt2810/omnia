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
_MEASURED = Text("Measured grades", "Điểm đã đo")
_HARD_CAP = Text("How long a late Hard waits", "Hard khi trễ chờ bao lâu")
_VERY_LATE = Text("Very late cards", "Thẻ trễ rất lâu")


class OverdueGuardSettings(PersistedModel):
    """Settings for the overdue guard."""

    ratio: float = Field(
        0.8,
        per_note_type=True,
        ge=0.0,
        le=10.0,
        title=Text("Late by at least", "Trễ ít nhất"),
        format="multiplier",
        section=_OVERDUE,
        description=Text(
            "Measured against the card's interval: at 0.8×, a 10-day card is overdue from 8 "
            "days late.\n\n"
            "When you answer an OVERDUE card, Overdue Guard lowers the grade to Hard "
            "(or Again) and caps how long Hard waits, so a card you forgot for a long time "
            "cannot jump to a big interval just because you pressed Good or Easy. It only "
            "ever lowers a grade.\n"
            "• Overdue when days late ÷ the card's current interval ≥ this.\n"
            "• 1.0× = a full interval late (a 10-day card ≥ 10 days late).\n"
            "• Higher triggers less often (more lenient); lower is stricter.",
            "Đo theo interval của thẻ: ở 0.8×, thẻ 10 ngày quá hạn khi trễ từ 8 ngày.\n\n"
            "Khi bạn trả lời một thẻ QUÁ HẠN, Overdue Guard hạ điểm xuống Hard "
            "(hoặc Again) và giới hạn thời gian chờ của Hard, để thẻ bạn đã quên từ lâu không "
            "nhảy lên một interval lớn chỉ vì bạn nhấn Good hay Easy. Nó chỉ hạ điểm, không "
            "bao giờ nâng.\n"
            "• Quá hạn khi số ngày trễ ÷ interval hiện tại của thẻ ≥ giá trị này.\n"
            "• 1.0× = trễ trọn một interval (thẻ 10 ngày trễ ≥ 10 ngày).\n"
            "• Cao hơn = ít khi kích hoạt (dễ dãi hơn); thấp hơn = chặt hơn.",
        ),
    )
    min_days: int = Field(
        2,
        per_note_type=True,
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
    trust_measured_from: float = Field(
        1.0,
        per_note_type=True,
        ge=0.5,
        le=1.0,
        title=Text("Trust a measured grade from", "Tin điểm đo được từ"),
        format="percent",
        section=_MEASURED,
        description=Text(
            "A late card's measured grade stands when its score reaches this.\n"
            "• A measured grade comes from Typing Accuracy (how much you typed right), Voice "
            "Answer (the key phrases you said) or a Memory Stages quiz.\n"
            "• At or above this score, Good or Easy stands: you proved you still remember "
            "the card after the delay.\n"
            "• Below it, Good or Easy becomes Hard, and Hard's wait is capped.\n"
            "• A measured grade is never turned into Again.",
            "Điểm đo được của thẻ trễ được giữ khi điểm số đạt mức này.\n"
            "• Điểm đo được đến từ Typing Accuracy (phần bạn gõ đúng), Voice Answer (các cụm "
            "từ khóa bạn nói) hoặc bài kiểm tra của Memory Stages.\n"
            "• Từ mức này trở lên, Good hay Easy được giữ: bạn đã chứng tỏ vẫn nhớ thẻ sau "
            "thời gian trễ.\n"
            "• Dưới mức này, Good hay Easy thành Hard, và thời gian chờ của Hard bị giới hạn.\n"
            "• Điểm đo được không bao giờ bị đổi thành Again.",
        ),
    )
    hard_cap_factor: float = Field(
        1.2,
        per_note_type=True,
        ge=1.0,
        le=3.0,
        step=0.1,
        title=Text(
            "Late Hard waits at most (× its interval)",
            "Hard khi trễ chờ tối đa (× interval cũ)",
        ),
        format="multiplier",
        section=_HARD_CAP,
        description=Text(
            "Keeps a late card answered Hard from jumping far out.\n"
            "• After an overdue card is graded Hard (lowered by Overdue Guard, measured or "
            "pressed), it waits at most this many times the interval it had before the "
            "review, and always at least one day more.\n"
            "• Example: 1.2× → a 10-day card answered Hard comes back in 12 days at most.\n"
            "• Only ever shortens: a Hard Anki already scheduled sooner is left alone.",
            "Giữ cho thẻ trễ được trả lời Hard không nhảy đi quá xa.\n"
            "• Sau khi thẻ quá hạn được chấm Hard (do Overdue Guard hạ, do đo được hay do bạn "
            "nhấn), thẻ chờ tối đa ngần này lần interval nó có trước lượt ôn, và luôn ít "
            "nhất thêm một ngày.\n"
            "• Ví dụ: 1.2× → thẻ 10 ngày được trả lời Hard quay lại sau tối đa 12 ngày.\n"
            "• Chỉ rút ngắn: Hard mà Anki đã xếp lịch sớm hơn thì được giữ nguyên.",
        ),
    )
    hard_cap_days: int = Field(
        0,
        per_note_type=True,
        ge=0,
        le=3650,
        title=Text("…and at most (days)", "…và tối đa (ngày)"),
        unit=_DAYS,
        off_label=Text("No limit", "Không giới hạn"),
        on_value=30,
        section=_HARD_CAP,
        description=Text(
            "A ceiling in days for the same cap, whatever the interval.\n"
            "• The late Hard waits the shorter of the two: the interval × the factor above, "
            "or this many days (still at least one day more than its interval).\n"
            "• No limit: only the factor above.",
            "Mức trần tính bằng ngày cho cùng giới hạn đó, bất kể interval.\n"
            "• Hard khi trễ chờ mức ngắn hơn trong hai: interval × hệ số ở trên, hoặc ngần "
            "này ngày (vẫn ít nhất thêm một ngày so với interval).\n"
            "• Không giới hạn: chỉ dùng hệ số ở trên.",
        ),
    )
    force_again_after_days: int = Field(
        0,
        per_note_type=True,
        ge=0,
        le=3650,
        title=Text("Again when Hard would wait over", "Again khi Hard vẫn chờ quá"),
        unit=_DAYS,
        off_label=Text("Never", "Không bao giờ"),
        # Switched on from 0 it starts at a week: 1 day would make almost every late press Again.
        on_value=7,
        section=_VERY_LATE,
        description=Text(
            "Force Again: sends a long-forgotten card back to relearning instead of keeping "
            "it far out.\n"
            "• Only for a grade nothing measured (a button press, Auto Flip's Good): after it "
            "is lowered to Hard, Again is graded instead if Hard would still schedule it more "
            "than this many days out.\n"
            "• A measured grade is never turned into Again.\n"
            "• Never (the default): Hard, with its wait capped as set above.\n"
            "• With FSRS, Again records the card as forgotten; nothing here measured that, "
            "so Never keeps a guess from wiping the card's memory state.",
            "Force Again: đưa thẻ đã quên từ lâu về học lại (relearning) thay vì giữ ở xa.\n"
            "• Chỉ với điểm không do đo đạc (một lần nhấn nút, Good của Auto Flip): sau khi "
            "bị hạ xuống Hard, thẻ được chấm Again nếu Hard vẫn xếp lịch thẻ xa hơn ngần này "
            "ngày.\n"
            "• Điểm đo được không bao giờ bị đổi thành Again.\n"
            "• Không bao giờ (mặc định): Hard, với thời gian chờ bị giới hạn như ở trên.\n"
            "• Với FSRS, Again ghi nhận thẻ là đã quên; ở đây không có gì đo điều đó, nên "
            "Không bao giờ giúp một phỏng đoán không xóa trạng thái trí nhớ của thẻ.",
        ),
    )
