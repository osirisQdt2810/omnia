"""Overdue Guard feature: force very overdue cards to Hard/Again via an ease transformer."""

from __future__ import annotations

import time
from typing import Any, Optional

from omnia.core import anki_compat
from omnia.core.plugin import FeaturePlugin, PluginContext
from omnia.core.registry import register
from omnia.core.reviewer.ease_pipeline import GraderStatus
from omnia.plugins.overdue_guard.config import OverdueGuardSettings
from omnia.plugins.overdue_guard.logic import OverdueRule

# Runs after typed_accuracy (priority 100). Lateness only suggests a weaker memory, so this is
# registered as a rule of thumb: it caps a grade nobody measured (a button press, an auto-flip
# Good) and leaves a typed grade, which measured the recall, alone.
_PRIORITY = 200
_MS_PER_DAY = 86_400_000
_SECS_PER_DAY = 86_400


@register("overdue_guard")
class OverdueGuardPlugin(FeaturePlugin):
    """Forces overdue cards to Hard/Again regardless of the pressed/decided ease."""

    name = "Overdue Guard"
    description = (
        "Force very overdue cards to Hard/Again regardless of the pressed button."
    )
    group = "Grading"
    tooltip = (
        "Caps the grade for very overdue cards (forces Hard/Again).\n"
        "Cooperates with Typing Accuracy: a grade read off your typed answer measured "
        "the recall, so Overdue Guard leaves it alone. It caps only grades nothing measured "
        "— your own button press, or Auto Flip's Good on a card without a typing box.\n"
        "Both can be on together — they run in order through the shared ease pipeline, "
        "not against each other.\n"
        "\n"
        "How “overdue” is measured:\n"
        "• interval (ivl) — the gap Anki scheduled between reviews.\n"
        "• days-late — how far past the due date you actually review it (on time = 0).\n"
        "• A card is overdue when days-late ÷ interval ≥ Overdue Ratio, once it is at "
        "least Min days late.\n"
        "\n"
        "Example: interval 10 days, reviewed 8 days late → 8 ÷ 10 = 0.8 ≥ 0.8 → overdue, "
        "capped to Hard. Reviewed on time → 0 ÷ 10 = 0 → never overdue."
    )
    order = 40
    config_model = OverdueGuardSettings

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
        return rule.forced_ease(ease, ivl_days, late_days, _hard_ivl_days(card))

    def _status(self, rule: OverdueRule, card: Any) -> GraderStatus:
        """Whether ``card`` is overdue by the rule, and what that would do to its grade."""
        timing = self._timing(card)
        if timing is None:
            return GraderStatus(
                self.id,
                self.name,
                "Overdue",
                "not overdue",
                "Never reviewed yet.",
                applies=False,
            )
        ivl_days, late_days = timing
        # The scheduler is asked for Hard's interval only when it matters (an overdue card).
        hard = _hard_ivl_days(card) if rule.is_overdue(ivl_days, late_days) else 0.0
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


def _hard_ivl_days(card: Any) -> float:
    """The interval, in days, a Hard press would give ``card``."""
    return (anki_compat.next_interval_seconds(card, 2) or 0) / _SECS_PER_DAY
