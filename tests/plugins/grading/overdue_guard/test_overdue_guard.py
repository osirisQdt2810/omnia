"""Tests for the overdue_guard feature (pure rule + the Anki-glue transformer)."""

from __future__ import annotations

from omnia.plugins.grading.overdue_guard import OverdueGuardPlugin
from omnia.plugins.grading.overdue_guard.detection.rule import OverdueRule


class TestOverdueRule:
    def test_not_overdue_when_interval_zero(self):
        rule = OverdueRule(ratio=0.8, min_days=2, force_again_after_days=0)
        assert rule.is_overdue(ivl_days=0, late_days=10) is False

    def test_not_overdue_below_min_days(self):
        rule = OverdueRule(ratio=0.1, min_days=5, force_again_after_days=0)
        assert rule.is_overdue(ivl_days=10, late_days=3) is False

    def test_overdue_when_ratio_and_min_days_met(self):
        rule = OverdueRule(ratio=0.8, min_days=2, force_again_after_days=0)
        assert rule.is_overdue(ivl_days=10, late_days=9) is True
        assert rule.is_overdue(ivl_days=10, late_days=5) is False  # 0.5 < 0.8

    def test_forced_ease_respects_explicit_again(self):
        rule = OverdueRule(0.5, 1, 0)
        assert rule.forced_ease(1, ivl_days=10, late_days=10, hard_ivl_days=3) is None

    def test_forced_ease_none_when_not_overdue(self):
        rule = OverdueRule(0.8, 2, 0)
        assert rule.forced_ease(3, ivl_days=10, late_days=1, hard_ivl_days=3) is None

    def test_forced_ease_hard_when_overdue(self):
        rule = OverdueRule(0.8, 2, 0)
        assert rule.forced_ease(3, ivl_days=10, late_days=10, hard_ivl_days=3) == 2

    def test_forced_ease_again_when_hard_interval_too_far(self):
        rule = OverdueRule(0.8, 2, force_again_after_days=7)
        assert rule.forced_ease(4, ivl_days=10, late_days=10, hard_ivl_days=30) == 1
        assert rule.forced_ease(4, ivl_days=10, late_days=10, hard_ivl_days=3) == 2


class TestOverdueGuardPlugin:
    def test_plugin_transformer_uses_anki_timing(self, monkeypatch):
        from omnia.core.system import anki_compat
        from tests.conftest import FakeCard

        # 100-day interval, last reviewed 200 days ago -> very overdue.
        now_ms = 200 * 86_400_000
        monkeypatch.setattr(anki_compat, "card_last_review_ms", lambda card: 0)
        monkeypatch.setattr(
            anki_compat, "next_interval_seconds", lambda card, ease: 5 * 86_400
        )
        monkeypatch.setattr("time.time", lambda: now_ms / 1000)

        rule = OverdueRule(ratio=0.8, min_days=2, force_again_after_days=0)
        card = FakeCard(ivl=100, id=1)
        assert OverdueGuardPlugin._forced_ease(rule, card, 3) == 2  # forced Hard

    def test_plugin_does_not_flag_on_time_review(self, monkeypatch):
        # Regression: late_days is days PAST DUE, not elapsed-since-last-review. A card reviewed
        # exactly when due (elapsed == interval) is 0 days late and must NOT be forced.
        from omnia.core.system import anki_compat
        from tests.conftest import FakeCard

        now_ms = 100 * 86_400_000  # reviewed 100 days ago, interval is 100 -> due today
        monkeypatch.setattr(anki_compat, "card_last_review_ms", lambda card: 0)
        monkeypatch.setattr(
            anki_compat, "next_interval_seconds", lambda card, ease: 5 * 86_400
        )
        monkeypatch.setattr("time.time", lambda: now_ms / 1000)

        rule = OverdueRule(ratio=0.8, min_days=2, force_again_after_days=0)
        card = FakeCard(ivl=100, id=1)
        assert (
            OverdueGuardPlugin._forced_ease(rule, card, 3) is None
        )  # on time, not overdue

    def test_disable_removes_transformer(self):
        import types

        from omnia.core.reviewer.ease_pipeline import EasePipeline
        from omnia.plugins.grading.overdue_guard.config import OverdueGuardSettings

        ease = EasePipeline()
        ctx = types.SimpleNamespace(settings=OverdueGuardSettings(), ease=ease)
        plugin = OverdueGuardPlugin()
        plugin.on_enable(ctx)
        assert ease.has_transformers() is True
        plugin.on_disable(ctx)
        assert ease.has_transformers() is False


class TestOverdueStatus:
    """What the rule says about a card, for the grading-status label."""

    def _rule(self, force_again_after_days=7):
        return OverdueRule(0.8, 2, force_again_after_days)

    def test_an_overdue_card_is_capped_to_hard(self):
        status = self._rule().status("overdue_guard", "Overdue Guard", 10, 12, 3)
        assert status.applies is True
        assert status.label == "Overdue"
        assert status.state == "overdue → Hard"
        assert status.reason.startswith("12 days late on a 10-day interval")

    def test_a_very_stale_card_is_forced_to_again(self):
        status = self._rule().status("overdue_guard", "Overdue Guard", 10, 12, 30)
        assert status.state == "overdue → Again"
        assert "Hard would still wait 30 days (over 7)" in status.reason

    def test_a_card_on_time_will_not_be_touched(self):
        status = self._rule().status("overdue_guard", "Overdue Guard", 10, 0, 3)
        assert status.applies is False
        assert status.state == "not overdue"
        assert status.reason == "On time; it counts as overdue from 8 days late."

    def test_a_little_late_says_when_it_would_count(self):
        status = self._rule().status("overdue_guard", "Overdue Guard", 3, 1.5, 1)
        assert status.applies is False
        assert status.reason == (
            "1.5 days late on a 3-day interval; it counts as overdue from 2.4 days late."
        )

    def test_a_card_without_a_day_interval(self):
        status = self._rule().status("overdue_guard", "Overdue Guard", 0, 0, 0)
        assert status.reason == "Not on a day interval yet."


class TestOverdueDescriber:
    def _enable(self):
        import types

        from omnia.core.reviewer.ease_pipeline import EasePipeline
        from omnia.plugins.grading.overdue_guard.config import OverdueGuardSettings

        ease = EasePipeline()
        ctx = types.SimpleNamespace(settings=OverdueGuardSettings(), ease=ease)
        plugin = OverdueGuardPlugin()
        plugin.on_enable(ctx)
        return plugin, ctx, ease

    def test_describes_an_overdue_card(self, monkeypatch):
        from omnia.core.system import anki_compat
        from tests.conftest import FakeCard

        monkeypatch.setattr(anki_compat, "card_last_review_ms", lambda card: 0)
        monkeypatch.setattr(
            anki_compat, "next_interval_seconds", lambda card, ease: 3 * 86_400
        )
        monkeypatch.setattr(
            "time.time", lambda: 22 * 86_400
        )  # 12 days past a 10-day ivl
        _plugin, _ctx, ease = self._enable()

        [status] = ease.describe_all(FakeCard(ivl=10, id=1))
        assert (status.plugin_id, status.state) == ("overdue_guard", "overdue → Hard")

    def test_a_card_never_reviewed_is_not_overdue(self, monkeypatch):
        from omnia.core.system import anki_compat
        from tests.conftest import FakeCard

        monkeypatch.setattr(anki_compat, "card_last_review_ms", lambda card: None)
        _plugin, _ctx, ease = self._enable()

        [status] = ease.describe_all(FakeCard(ivl=0, id=1))
        assert status.applies is False
        assert status.reason == "Never reviewed yet."

    def test_the_scheduler_is_not_asked_for_a_card_on_time(self, monkeypatch):
        from omnia.core.system import anki_compat
        from tests.conftest import FakeCard

        asked: list = []
        monkeypatch.setattr(anki_compat, "card_last_review_ms", lambda card: 0)
        monkeypatch.setattr(
            anki_compat, "next_interval_seconds", lambda *a: asked.append(a) or 0
        )
        monkeypatch.setattr("time.time", lambda: 10 * 86_400)
        _plugin, _ctx, ease = self._enable()

        ease.describe_all(FakeCard(ivl=10, id=1))
        assert asked == []

    def test_grading_a_card_on_time_does_not_ask_the_scheduler(self, monkeypatch):
        from omnia.core.system import anki_compat
        from tests.conftest import FakeCard

        asked: list = []
        monkeypatch.setattr(anki_compat, "card_last_review_ms", lambda card: 0)
        monkeypatch.setattr(
            anki_compat, "next_interval_seconds", lambda *a: asked.append(a) or 0
        )
        monkeypatch.setattr("time.time", lambda: 10 * 86_400)
        _plugin, _ctx, ease = self._enable()

        assert ease.compute_ease(FakeCard(ivl=10, id=1), 3) == 3
        assert asked == []

    def test_disable_removes_the_describer(self):
        plugin, ctx, ease = self._enable()
        plugin.on_disable(ctx)
        assert ease.describe_all(object()) == []
