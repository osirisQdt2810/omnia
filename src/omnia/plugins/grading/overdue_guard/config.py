"""Overdue-guard settings model (the plugin's own Pydantic v1 config).

Co-located with the plugin; the generic settings form is derived from it via
:func:`omnia.core.components.config.schema.schema_from_model`. Field descriptions become GUI tooltips
and ``ge``/``le`` bounds drive the numeric widgets.
"""

from __future__ import annotations

from typing import Any

from pydantic import Field, root_validator

from omnia.core.components.config.base import PersistedModel
from omnia.core.language.i18n import Help, Text
from omnia.core.reviewer.ease_pipeline import GradeSource

_DAYS = Text("days", "ngày")
_OVERDUE = Text("When a card counts as overdue", "Khi nào thẻ tính là quá hạn")
_TRUSTED = Text("Trusted answers", "Câu trả lời đáng tin")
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
        description=Help(
            what=Text(
                "How late a card must be, against its interval, to count as overdue.",
                "Thẻ phải trễ tới đâu, so với interval của nó, để tính là quá hạn.",
            ),
            why=Text(
                "When you answer an OVERDUE card, Overdue Guard lowers the grade to "
                "Hard (or Again) and caps how long Hard waits, so a card you forgot "
                "for a long time cannot jump to a big interval just because you "
                "pressed Good or Easy.",
                "Khi bạn trả lời một thẻ QUÁ HẠN, Overdue Guard hạ điểm xuống Hard "
                "(hoặc Again) và giới hạn thời gian chờ của Hard, để thẻ bạn đã quên "
                "từ lâu không nhảy lên một interval lớn chỉ vì bạn nhấn Good hay "
                "Easy.",
            ),
            formula=Text(
                "Overdue when days late ÷ the card's current interval ≥ this.",
                "Quá hạn khi số ngày trễ ÷ interval hiện tại của thẻ ≥ giá trị này.",
            ),
            example=(
                Text(
                    "At 0.8×, a 10-day card is overdue from 8 days late.",
                    "Ở 0.8×, thẻ 10 ngày quá hạn khi trễ từ 8 ngày.",
                ),
                Text(
                    "1.0× = a full interval late (a 10-day card ≥ 10 days late).",
                    "1.0× = trễ trọn một interval (thẻ 10 ngày trễ ≥ 10 ngày).",
                ),
            ),
            details=(
                Text(
                    "Higher triggers less often (more lenient); lower is stricter.",
                    "Cao hơn = ít khi kích hoạt (dễ dãi hơn); thấp hơn = chặt hơn.",
                ),
                Text(
                    "It only ever lowers a grade.",
                    "Nó chỉ hạ điểm, không bao giờ nâng.",
                ),
            ),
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
        description=Help(
            what=Text(
                "A card is never treated as overdue until it is at least this many "
                "days late, whatever the ratio.",
                "Thẻ không bao giờ bị coi là quá hạn cho tới khi trễ ít nhất ngần này "
                "ngày, bất kể tỉ lệ.",
            ),
            why=Text(
                "So a short card a day or two late is left alone.",
                "Để thẻ interval ngắn trễ một hai ngày được giữ nguyên.",
            ),
            example=Text(
                "2 → a 1-day card that is 1 day late is left alone; it is only capped "
                "once it is 2 or more days late.",
                "2 → thẻ 1 ngày trễ 1 ngày được giữ nguyên; nó chỉ bị hạ điểm khi trễ "
                "từ 2 ngày.",
            ),
        ),
    )
    trust_typed: bool = Field(
        True,
        per_note_type=True,
        title=Text("Typed answers keep their grade", "Câu trả lời gõ giữ điểm"),
        section=_TRUSTED,
        description=Help(
            what=Text(
                "Keep the grade of an answer typed into the card's box on a late card.",
                "Giữ điểm của câu trả lời gõ vào ô gõ trên thẻ trễ.",
            ),
            why=Text(
                "On: Answer Grading's grade of what you typed stands (a spoken answer "
                "typed into the box counts as typed).",
                "Bật: điểm Answer Grading chấm phần bạn gõ được giữ (câu nói được gõ "
                "vào ô cũng tính là gõ).",
            ),
            details=Text(
                "Off: its Good or Easy becomes Hard, and Hard's wait is capped.",
                "Tắt: Good hay Easy của nó thành Hard, và thời gian chờ của Hard bị "
                "giới hạn.",
            ),
            watch_out=Text(
                "A measured grade is never turned into Again.",
                "Điểm đo được không bao giờ bị đổi thành Again.",
            ),
        ),
    )
    trust_spoken: bool = Field(
        True,
        per_note_type=True,
        title=Text("Spoken answers keep their grade", "Câu trả lời nói giữ điểm"),
        section=_TRUSTED,
        description=Help(
            what=Text(
                "Keep the grade Voice Answer read off what you said, on a late card.",
                "Giữ điểm Voice Answer chấm từ những gì bạn nói, trên thẻ trễ.",
            ),
            why=Text(
                "Saying the answer is recall, so its grade can be trusted even late.",
                "Nói ra đáp án là tự nhớ lại, nên điểm của nó đáng tin cả khi thẻ trễ.",
            ),
            watch_out=Text(
                "Off: its Good or Easy becomes Hard.",
                "Tắt: Good hay Easy của nó thành Hard.",
            ),
        ),
    )
    trust_choice: bool = Field(
        False,
        per_note_type=True,
        title=Text(
            "Choices and quizzes keep their grade", "Lựa chọn và bài kiểm tra giữ điểm"
        ),
        section=_TRUSTED,
        description=Help(
            what=Text(
                "Keep the grade of an option picked, or of a card's own quiz, on a "
                "late card.",
                "Giữ điểm của một lựa chọn, hoặc bài kiểm tra riêng của thẻ, trên thẻ "
                "trễ.",
            ),
            why=Text(
                "Off (the default): picking shows you recognise the answer, which is "
                "weaker proof than recalling it, so its Good becomes Hard.",
                "Tắt (mặc định): chọn đúng cho thấy bạn nhận ra đáp án, chưa chắc "
                "bằng tự nhớ ra, nên Good của nó thành Hard.",
            ),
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
        description=Help(
            what=Text(
                "After an overdue card is graded Hard (lowered by Overdue Guard, "
                "measured or pressed), it waits at most this many times the interval "
                "it had before the review.",
                "Sau khi thẻ quá hạn được chấm Hard (do Overdue Guard hạ, do đo được "
                "hay do bạn nhấn), thẻ chờ tối đa ngần này lần interval nó có trước "
                "lượt ôn.",
            ),
            why=Text(
                "Keeps a late card answered Hard from jumping far out.",
                "Giữ cho thẻ trễ được trả lời Hard không nhảy đi quá xa.",
            ),
            example=Text(
                "1.2× → a 10-day card answered Hard comes back in 12 days at most.",
                "1.2× → thẻ 10 ngày được trả lời Hard quay lại sau tối đa 12 ngày.",
            ),
            details=Text(
                "It always waits at least one day more than before.",
                "Thẻ luôn chờ ít nhất thêm một ngày so với trước.",
            ),
            watch_out=Text(
                "Only ever shortens: a Hard Anki already scheduled sooner is left "
                "alone.",
                "Chỉ rút ngắn: Hard mà Anki đã xếp lịch sớm hơn thì được giữ nguyên.",
            ),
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
        description=Help(
            what=Text(
                "A ceiling in days for the same cap, whatever the interval.",
                "Mức trần tính bằng ngày cho cùng giới hạn đó, bất kể interval.",
            ),
            why=Text(
                "A very long interval × the factor could still be months; this bounds "
                "it.",
                "Một interval rất dài × hệ số vẫn có thể là vài tháng; mục này chặn "
                "nó lại.",
            ),
            formula=Text(
                "The late Hard waits the shorter of the two: the interval × the "
                "factor above, or this many days (still at least one day more than "
                "its interval).",
                "Hard khi trễ chờ mức ngắn hơn trong hai: interval × hệ số ở trên, "
                "hoặc ngần này ngày (vẫn ít nhất thêm một ngày so với interval).",
            ),
            watch_out=Text(
                "No limit: only the factor above.",
                "Không giới hạn: chỉ dùng hệ số ở trên.",
            ),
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
        description=Help(
            what=Text(
                "Force Again: sends a long-forgotten card back to relearning instead "
                "of keeping it far out.",
                "Force Again: đưa thẻ đã quên từ lâu về học lại (relearning) thay vì "
                "giữ ở xa.",
            ),
            why=Text(
                "Only for a grade nothing measured (a button press, Auto Flip's "
                "Good): after it is lowered to Hard, Again is graded instead if Hard "
                "would still schedule it more than this many days out.",
                "Chỉ với điểm không do đo đạc (một lần nhấn nút, Good của Auto Flip): "
                "sau khi bị hạ xuống Hard, thẻ được chấm Again nếu Hard vẫn xếp lịch "
                "thẻ xa hơn ngần này ngày.",
            ),
            details=Text(
                "Never (the default): Hard, with its wait capped as set above.",
                "Không bao giờ (mặc định): Hard, với thời gian chờ bị giới hạn như ở "
                "trên.",
            ),
            watch_out=(
                Text(
                    "A measured grade is never turned into Again.",
                    "Điểm đo được không bao giờ bị đổi thành Again.",
                ),
                Text(
                    "With FSRS, Again records the card as forgotten; nothing here "
                    "measured that, so Never keeps a guess from wiping the card's "
                    "memory state.",
                    "Với FSRS, Again ghi nhận thẻ là đã quên; ở đây không có gì đo "
                    "điều đó, nên Không bao giờ giúp một phỏng đoán không xóa trạng "
                    "thái trí nhớ của thẻ.",
                ),
            ),
        ),
    )

    # pydantic v1's root_validator is untyped, so mypy calls the decorated method untyped.
    @root_validator(pre=True)  # type: ignore[misc]
    @classmethod
    def _drop_retired_keys(cls, values: dict[str, Any]) -> dict[str, Any]:
        """Forget ``trust_measured_from``: trust is by source since ADR-094.

        Translated, never refused (ADR-024): an older section still loads, and the key is not
        written again.
        """
        if "trust_measured_from" not in values:
            return values
        return {k: v for k, v in values.items() if k != "trust_measured_from"}

    def trusted_sources(self) -> frozenset[GradeSource]:
        """The answers whose measured grade stands on a late card."""
        ticks = (
            (self.trust_typed, GradeSource.TYPED),
            (self.trust_spoken, GradeSource.SPOKEN),
            (self.trust_choice, GradeSource.CHOICE),
        )
        return frozenset(source for ticked, source in ticks if ticked)
