"""Overdue Guard feature: force very overdue cards to Hard/Again via an ease transformer."""

from __future__ import annotations

import time
from collections.abc import Callable, Mapping
from typing import Any, Optional

from omnia.core.language import i18n
from omnia.core.language.i18n import Text, t
from omnia.core.plugin import FeaturePlugin, PluginContext
from omnia.core.registry import register
from omnia.core.reviewer.ease_pipeline import GraderStatus
from omnia.core.system import anki_compat
from omnia.plugins.grading.overdue_guard.config import OverdueGuardSettings
from omnia.plugins.grading.overdue_guard.detection.preview import ExampleCard, GradePath
from omnia.plugins.grading.overdue_guard.detection.rule import (
    OverdueRule,
    not_overdue_state,
    overdue_label,
)

# Runs after typed_accuracy (priority 100). Lateness only suggests a weaker memory, so this is
# registered as a rule of thumb: it caps a grade nobody measured (a button press, an auto-flip
# Good) and leaves a typed grade, which measured the recall, alone.
_PRIORITY = 200
_MS_PER_DAY = 86_400_000
_SECS_PER_DAY = 86_400

# Its line on the settings overview (``status_summary``).
_SUMMARY_CAPS = Text(
    "Caps to Hard from {ratio}× the interval late",
    "Hạ xuống Hard khi trễ từ {ratio}× interval",
)
_SUMMARY_AGAIN = Text(
    "Again when Hard would wait over {days} days",
    "Again khi Hard vẫn hẹn quá {days} ngày",
)


@register("overdue_guard")
class OverdueGuardPlugin(FeaturePlugin):
    """Forces overdue cards to Hard/Again regardless of the pressed/decided ease."""

    name = "Overdue Guard"
    description = Text(
        "Force very overdue cards to Hard/Again regardless of the pressed button.",
        "Ép thẻ quá hạn lâu về Hard/Again, bất kể bạn nhấn nút nào.",
    )
    group = "Grading"
    tooltip = Text(
        "**What it is**\n"
        "- A safety rule for cards reviewed long after they were due, so a "
        "half-forgotten card cannot jump to a long interval.\n"
        "\n"
        "**What it does on your cards**\n"
        "- An overdue card answered Hard, Good or Easy is graded Hard; Again stays "
        "Again.\n"
        "- If Hard would still schedule it more than 7 days out, it is graded Again "
        "(Never turns this off).\n"
        "- A grade measured from your typing (Typing Accuracy) is left alone.\n"
        "\n"
        "**Example**\n"
        "- Interval 2 days, reviewed 2 days late: 2 ÷ 2 = 1 reaches the ratio of 0.8, "
        "and Hard schedules it a few days out, so Good becomes Hard.\n"
        "- Interval 30 days, reviewed 30 days late: overdue too, but Hard would still "
        "schedule it weeks out (more than 7 days), so Good becomes Again. On time: "
        "0 ÷ 30 = 0, never overdue.\n"
        "\n"
        "**Terms**\n"
        "- **Days late** — how far past the due date you review it.\n"
        "- **Overdue** — days late at least 0.8× the interval (Late by at least), and "
        "at least 2 days (And at least).",
        "**Đây là gì**\n"
        "- Một quy tắc an toàn cho thẻ được ôn rất lâu sau ngày đến hạn, để thẻ đã quên "
        "một nửa không nhảy lên một interval dài.\n"
        "\n"
        "**Tác dụng trên thẻ của bạn**\n"
        "- Thẻ quá hạn được trả lời Hard, Good hoặc Easy sẽ bị chấm Hard; Again vẫn là "
        "Again.\n"
        "- Nếu Hard vẫn xếp lịch thẻ xa hơn 7 ngày, thẻ bị chấm Again (chọn Không bao giờ "
        "để tắt điều này).\n"
        "- Điểm đo từ phần gõ của bạn (Typing Accuracy) được giữ nguyên.\n"
        "\n"
        "**Ví dụ**\n"
        "- Interval 2 ngày, ôn trễ 2 ngày: 2 ÷ 2 = 1 chạm tỉ lệ 0.8, và Hard xếp lịch "
        "thẻ vài ngày sau, nên Good thành Hard.\n"
        "- Interval 30 ngày, ôn trễ 30 ngày: cũng quá hạn, nhưng Hard vẫn xếp lịch thẻ "
        "vài tuần sau (xa hơn 7 ngày), nên Good thành Again. Đúng hạn: 0 ÷ 30 = 0, không "
        "bao giờ quá hạn.\n"
        "\n"
        "**Thuật ngữ**\n"
        "- **Số ngày trễ** — bạn ôn thẻ trễ bao nhiêu ngày so với ngày đến hạn.\n"
        "- **Quá hạn** — số ngày trễ ít nhất 0.8× interval (Trễ ít nhất), và ít nhất "
        "2 ngày (Và trễ ít nhất).",
    )
    usage = Text(
        "Turn it on and review as usual: Good or Easy on a long-overdue card becomes "
        "Hard, or Again if very stale.",
        "Bật tính năng rồi ôn như thường: Good hay Easy trên thẻ quá hạn lâu sẽ thành "
        "Hard, hoặc Again nếu để quá lâu.",
    )
    guide = "overdue-guard"
    order = 40
    config_model = OverdueGuardSettings

    def status_summary(
        self,
        values: Mapping[str, Any],
        *,
        describe_shortcut: Callable[[str], str] = str,
    ) -> str:
        """When it caps a grade and when it escalates, on the settings overview."""
        settings = OverdueGuardSettings.parse_obj(values)
        parts = [_SUMMARY_CAPS.format(ratio=f"{settings.ratio:g}")]
        if settings.force_again_after_days > 0:
            parts.append(_SUMMARY_AGAIN.format(days=settings.force_again_after_days))
        return i18n.join(" · ", parts)

    def settings_preview(
        self, values: Mapping[str, Any], example: Mapping[str, Any]
    ) -> dict[str, Any]:
        """The grade path of the example card on its settings page (:class:`GradePath`)."""
        settings = OverdueGuardSettings.parse_obj(values)
        return GradePath(settings, ExampleCard.of(example)).payload()

    def on_enable(self, ctx: PluginContext) -> None:
        settings = ctx.settings
        rule = OverdueRule(
            ratio=settings.ratio,
            min_days=settings.min_days,
            force_again_after_days=settings.force_again_after_days,
        )

        def transform(card: Any, ease: int) -> Optional[int]:
            return self._forced_ease(rule, card, ease)

        ctx.ease.add_transformer(
            self.id, transform, priority=_PRIORITY, yields_to_measured=True
        )
        ctx.ease.add_describer(
            self.id, lambda card: self._status(rule, card), priority=_PRIORITY
        )

    def on_disable(self, ctx: PluginContext) -> None:
        ctx.ease.remove_transformer(self.id)
        ctx.ease.remove_describer(self.id)

    @staticmethod
    def _forced_ease(rule: OverdueRule, card: Any, ease: int) -> Optional[int]:
        """Gather card timing from Anki and ask the pure rule for the forced ease."""
        timing = OverdueGuardPlugin._timing(card)
        if timing is None:
            return None
        ivl_days, late_days = timing
        # The scheduler is asked for Hard's interval only when it matters.
        if not rule.is_overdue(ivl_days, late_days):
            return None
        return rule.forced_ease(
            ease, ivl_days, late_days, OverdueGuardPlugin._hard_ivl_days(card)
        )

    def _status(self, rule: OverdueRule, card: Any) -> GraderStatus:
        """Whether ``card`` is overdue by the rule, and what that would do to its grade."""
        timing = self._timing(card)
        if timing is None:
            return GraderStatus(
                self.id,
                self.name,
                overdue_label(),
                not_overdue_state(),
                t("Never reviewed yet.", "Thẻ chưa được ôn lần nào."),
                applies=False,
            )
        ivl_days, late_days = timing
        # The scheduler is asked for Hard's interval only when it matters (an overdue card).
        hard = (
            self._hard_ivl_days(card) if rule.is_overdue(ivl_days, late_days) else 0.0
        )
        return rule.status(self.id, self.name, ivl_days, late_days, hard)

    @staticmethod
    def _timing(card: Any) -> Optional[tuple[float, float]]:
        """``(interval days, days late)`` for ``card``, or None when it was never reviewed."""
        last_review_ms = anki_compat.card_last_review_ms(card)
        if last_review_ms is None:
            return None
        ivl_days = float(getattr(card, "ivl", 0))
        # late_days is days PAST DUE = elapsed-since-last-review minus the scheduled interval.
        # (Reviewing on time => ~0.) The rule's ratio/min_days are defined against days-past-due,
        # matching the config tooltip ("0.8 ≈ 80% past due") and OverdueRule's docstring — not
        # raw elapsed days, which would flag every on-time mature card.
        elapsed_days = (time.time() * 1000 - last_review_ms) / _MS_PER_DAY
        return ivl_days, elapsed_days - ivl_days

    @staticmethod
    def _hard_ivl_days(card: Any) -> float:
        """The interval, in days, a Hard press would give ``card``."""
        return (anki_compat.next_interval_seconds(card, 2) or 0) / _SECS_PER_DAY
