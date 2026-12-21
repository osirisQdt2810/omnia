"""Overdue Guard feature: lower very overdue cards' grades and cap a late Hard's wait."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any, Optional

from omnia.core.components.config.note_types import NoteTypeSettings
from omnia.core.language import i18n
from omnia.core.language.i18n import Text, t
from omnia.core.plugin import FeaturePlugin, PluginContext
from omnia.core.registry import register
from omnia.core.reviewer.ease_pipeline import (
    EasePipeline,
    GraderStatus,
    GradeSource,
    MeasuredEase,
)
from omnia.plugins.grading.overdue_guard.config import OverdueGuardSettings
from omnia.plugins.grading.overdue_guard.detection.late_card import LateCard
from omnia.plugins.grading.overdue_guard.detection.preview import ExampleCard, GradePath
from omnia.plugins.grading.overdue_guard.detection.rule import (
    EASE_GOOD,
    OverdueRule,
    not_overdue_state,
    overdue_label,
)
from omnia.plugins.grading.overdue_guard.scheduling import HardCap, HardRescheduler

# A rule of thumb, after the graders (Answer Grading 100, Voice Answer 105) by default, so it
# sees their MeasuredEase and its source: lateness only suggests a weaker memory, so a grade
# measured off a trusted kind of answer stands, and a measured grade is never made Again
# (ADR-094). The learner may move it in Grading Status; before a grader, it loses its cap.
_PRIORITY = 200

# Its line on the settings overview (``status_summary``).
_SUMMARY_LOWERS = Text(
    "Lowers to Hard from {ratio}× the interval late",
    "Hạ xuống Hard khi trễ từ {ratio}× interval",
)
_SUMMARY_CAP = Text(
    "Hard waits at most {factor}× the interval",
    "Hard chờ tối đa {factor}× interval",
)
_SUMMARY_CAP_DAYS = Text(
    "Hard waits at most {factor}× the interval and {days} days",
    "Hard chờ tối đa {factor}× interval và {days} ngày",
)
_SUMMARY_AGAIN = Text(
    "Again when Hard would wait over {days} days",
    "Again khi Hard vẫn hẹn quá {days} ngày",
)


@register("overdue_guard")
class OverdueGuardPlugin(FeaturePlugin):
    """Lowers overdue cards' grades to Hard (or Again) and caps how long a late Hard waits."""

    name = "Overdue Guard"
    description = Text(
        "Lower very overdue cards to Hard and cap how long a late Hard waits.",
        "Hạ thẻ quá hạn lâu xuống Hard và giới hạn thời gian chờ của Hard khi trễ.",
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
        "- A late Hard waits at most 1.2× the interval the card had (Late Hard waits at "
        "most).\n"
        "- A measured grade stands when its kind of answer is ticked under Trusted answers "
        "(typed and spoken by default, not choices); otherwise Good or Easy becomes Hard. A "
        "measured grade never becomes Again.\n"
        "\n"
        "**Example**\n"
        "- Interval 10 days, reviewed 9 days late: 9 ÷ 10 = 0.9 reaches the ratio of 0.8, "
        "so Good becomes Hard, and Hard comes back in 12 days at most.\n"
        "- The same card typed right: Good stands. Picked right among options: Hard. On "
        "time: 0 ÷ 10 = 0, never overdue.\n"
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
        "- Hard khi trễ chờ tối đa 1.2× interval thẻ đã có (Hard khi trễ chờ tối đa).\n"
        "- Điểm đo được được giữ khi loại câu trả lời của nó được tick trong Câu trả lời "
        "đáng tin (mặc định là gõ và nói, không gồm lựa chọn); nếu không, Good hay Easy "
        "thành Hard. Điểm đo được không bao giờ thành Again.\n"
        "\n"
        "**Ví dụ**\n"
        "- Interval 10 ngày, ôn trễ 9 ngày: 9 ÷ 10 = 0.9 chạm tỉ lệ 0.8, nên Good thành "
        "Hard, và Hard quay lại sau tối đa 12 ngày.\n"
        "- Cùng thẻ đó gõ đúng: Good được giữ. Chọn đúng giữa các lựa chọn: Hard. Đúng "
        "hạn: 0 ÷ 10 = 0, không bao giờ quá hạn.\n"
        "\n"
        "**Thuật ngữ**\n"
        "- **Số ngày trễ** — bạn ôn thẻ trễ bao nhiêu ngày so với ngày đến hạn.\n"
        "- **Quá hạn** — số ngày trễ ít nhất 0.8× interval (Trễ ít nhất), và ít nhất "
        "2 ngày (Và trễ ít nhất).",
    )
    usage = Text(
        "Turn it on and review as usual: Good or Easy on a long-overdue card becomes "
        "Hard, and Hard comes back soon.",
        "Bật tính năng rồi ôn như thường: Good hay Easy trên thẻ quá hạn lâu sẽ thành "
        "Hard, và Hard quay lại sớm.",
    )
    guide = "overdue-guard"
    order = 40
    config_model = OverdueGuardSettings

    def __init__(self) -> None:
        self._rescheduler: Optional[HardRescheduler] = None
        # The settings per note type (ADR-090): each card is weighed by its note type's rule.
        self._per_type: Optional[NoteTypeSettings[OverdueGuardSettings]] = None

    def status_summary(
        self,
        values: Mapping[str, Any],
        *,
        describe_shortcut: Callable[[str], str] = str,
    ) -> str:
        """When it caps a grade and when it escalates, on the settings overview."""
        settings = OverdueGuardSettings.parse_obj(values)
        factor = f"{settings.hard_cap_factor:g}"
        parts = [
            _SUMMARY_LOWERS.format(ratio=f"{settings.ratio:g}"),
            (
                _SUMMARY_CAP_DAYS.format(factor=factor, days=settings.hard_cap_days)
                if settings.hard_cap_days > 0
                else _SUMMARY_CAP.format(factor=factor)
            ),
        ]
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
        per_type = NoteTypeSettings.of(ctx, OverdueGuardSettings)
        self._per_type = per_type
        rescheduler = HardRescheduler(self._rules_of(per_type.base)[1])
        rescheduler.install()
        self._rescheduler = rescheduler
        pipeline = ctx.ease

        def transform(card: Any, ease: int, *, apply: bool = True) -> Optional[int]:
            if not per_type.enabled_on(card):
                # Switched off here: no forced grade, and no cap noted for this answer.
                if apply:
                    rescheduler.expect(None, None, None)
                return None
            rule, cap = per_type.derived(card, self._rules_of)
            return self._forced_ease(
                rule, rescheduler, card, ease, apply=apply, cap=cap
            )

        def describe(card: Any) -> GraderStatus:
            if not per_type.enabled_on(card):
                return GraderStatus.off_here(self.id, self.name, overdue_label())
            rule, cap = per_type.derived(card, self._rules_of)
            return self._status(rule, cap, pipeline, card)

        ctx.ease.add_transformer(
            self.id, transform, _PRIORITY, rule=True, describer=describe
        )

    def on_disable(self, ctx: PluginContext) -> None:
        ctx.ease.remove_transformer(self.id)
        if self._rescheduler is not None:
            self._rescheduler.uninstall()
            self._rescheduler = None
        self._per_type = None

    @staticmethod
    def _rules_of(settings: OverdueGuardSettings) -> tuple[OverdueRule, HardCap]:
        """The rule and the cap ``settings`` describe (one note type's, or the feature's)."""
        rule = OverdueRule(
            ratio=settings.ratio,
            min_days=settings.min_days,
            force_again_after_days=settings.force_again_after_days,
            trusted=settings.trusted_sources(),
        )
        return rule, HardCap(settings.hard_cap_factor, settings.hard_cap_days)

    @staticmethod
    def _forced_ease(
        rule: OverdueRule,
        rescheduler: HardRescheduler,
        card: Any,
        ease: int,
        *,
        apply: bool = True,
        cap: Optional[HardCap] = None,
    ) -> Optional[int]:
        """Gather card timing from Anki and ask the pure rule for the forced ease.

        A real answer (``apply``) also tells the rescheduler which overdue card is being
        answered, its interval before the review and the cap of its note type (``cap``; None:
        the feature's), for the cap once Anki has scheduled it; a preview never does.
        """
        late = LateCard.read(card)
        overdue = late is not None and rule.is_overdue(late.ivl_days, late.late_days)
        if apply:
            rescheduler.expect(
                getattr(card, "id", None) if overdue else None,
                late.ivl_days if late is not None and overdue else None,
                cap,
            )
        if late is None or not overdue:
            return None
        source = ease.source if isinstance(ease, MeasuredEase) else None
        # The scheduler is asked for Hard's interval only when Force Again may read it.
        hard = late.hard_days() if source is None else 0.0
        return rule.forced_ease(ease, late.ivl_days, late.late_days, hard, source)

    def _status(
        self, rule: OverdueRule, cap: HardCap, pipeline: EasePipeline, card: Any
    ) -> GraderStatus:
        """Whether ``card`` is overdue by the rule, and what that does to its grade and wait."""
        late = LateCard.read(card)
        if late is None:
            return GraderStatus(
                self.id,
                self.name,
                overdue_label(),
                not_overdue_state(),
                t("Never reviewed yet.", "Thẻ chưa được ôn lần nào."),
                applies=False,
            )
        if not rule.is_overdue(late.ivl_days, late.late_days):
            # The scheduler is asked for Hard's interval only when it matters.
            return rule.status(self.id, self.name, late.ivl_days, late.late_days, 0.0)
        hard = late.hard_days()
        ease, source = self._graded(pipeline, card)
        return rule.status(
            self.id,
            self.name,
            late.ivl_days,
            late.late_days,
            hard,
            ease=ease,
            source=source,
            capped_days=cap.shortened(late.ivl_days, hard),
        )

    def _graded(
        self, pipeline: EasePipeline, card: Any
    ) -> tuple[int, Optional[GradeSource]]:
        """The grade reaching this rule on ``card`` now: a measured one, else a Good press.

        A preview fold (it consumes nothing): a grade measured after the card was drawn (a
        typed answer, a choice) is announced on the status bus, and this is asked again.
        """
        decision = pipeline.decide(card, EASE_GOOD, apply=False)
        graded = decision.graded
        if graded is not None and graded.plugin_id != self.id:
            return graded.after, graded.source
        return EASE_GOOD, None
