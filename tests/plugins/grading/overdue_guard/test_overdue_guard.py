"""Tests for the overdue_guard feature (pure rule + the Anki-glue transformer)."""

from __future__ import annotations

import types

import pytest

from omnia.core.reviewer.ease_pipeline import EasePipeline, GradeSource, MeasuredEase
from omnia.core.system import anki_compat
from omnia.plugins.grading.overdue_guard import OverdueGuardPlugin
from omnia.plugins.grading.overdue_guard.config import OverdueGuardSettings
from omnia.plugins.grading.overdue_guard.detection.rule import OverdueRule
from omnia.plugins.grading.overdue_guard.scheduling import HardCap, HardRescheduler
from tests.conftest import FakeCard

_DAY = 86_400


def _rescheduler() -> HardRescheduler:
    return HardRescheduler(HardCap(1.2))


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
        assert (
            OverdueGuardPlugin._forced_ease(rule, _rescheduler(), card, 3) == 2
        )  # forced Hard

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
            OverdueGuardPlugin._forced_ease(rule, _rescheduler(), card, 3) is None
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


def _late(monkeypatch, *, hard_days: float = 3.0, late: float = 12.0, ivl: int = 10):
    """An Anki where every card was reviewed ``ivl + late`` days ago and Hard gives ``hard_days``."""
    monkeypatch.setattr(anki_compat, "card_last_review_ms", lambda card: 0)
    monkeypatch.setattr(
        anki_compat,
        "next_interval_seconds",
        lambda card, ease: int(hard_days * _DAY) if ease == 2 else 40 * _DAY,
    )
    monkeypatch.setattr("time.time", lambda: (ivl + late) * _DAY)
    return FakeCard(ivl=ivl, id=1)


def _enabled(*, measured=None, **settings):
    """Overdue Guard on a real pipeline, behind a grader staging ``measured`` (or nothing)."""
    ease = EasePipeline()
    if measured is not None:
        ease.add_transformer("typed", lambda card, e, **_: measured, priority=100)
    ctx = types.SimpleNamespace(settings=OverdueGuardSettings(**settings), ease=ease)
    plugin = OverdueGuardPlugin()
    plugin.on_enable(ctx)
    return plugin, ctx, ease


TYPED, SPOKEN, CHOICE = GradeSource.TYPED, GradeSource.SPOKEN, GradeSource.CHOICE


class TestMeasuredGradesOnALateCard:
    """It weighs a measured grade by its source (ADR-094): trusted ones stand."""

    @pytest.mark.parametrize(
        ("measured", "graded"),
        [
            (
                MeasuredEase(3, 0.7, TYPED),
                3,
            ),  # typed is trusted by default: Good stands
            (MeasuredEase(4, 1.0, SPOKEN), 4),  # spoken too, Easy included
            (MeasuredEase(3, 1.0, CHOICE), 2),  # a choice is not: Hard
            (MeasuredEase(2, 1.0, CHOICE), 2),  # a measured Hard stays Hard
            (MeasuredEase(1, 0.0, CHOICE), 1),  # a measured Again is left alone
        ],
    )
    def test_the_source_decides(self, monkeypatch, measured, graded):
        card = _late(monkeypatch)
        _plugin, _ctx, ease = _enabled(measured=measured)

        assert ease.compute_ease(card, 3) == graded

    def test_ticking_choices_keeps_a_choice(self, monkeypatch):
        card = _late(monkeypatch)
        _plugin, _ctx, ease = _enabled(
            measured=MeasuredEase(3, 1.0, CHOICE), trust_choice=True
        )

        assert ease.compute_ease(card, 3) == 3

    def test_unticking_typed_lowers_a_typed_good(self, monkeypatch):
        card = _late(monkeypatch)
        _plugin, _ctx, ease = _enabled(
            measured=MeasuredEase(3, 1.0, TYPED), trust_typed=False
        )

        assert ease.compute_ease(card, 3) == 2

    def test_a_measured_grade_never_becomes_again(self, monkeypatch):
        # Force Again on, and Hard would wait far past it: still Hard, never a lapse.
        card = _late(monkeypatch, hard_days=30)
        _plugin, _ctx, ease = _enabled(
            measured=MeasuredEase(3, 0.5, CHOICE), force_again_after_days=7
        )

        assert ease.compute_ease(card, 3) == 2

    def test_force_again_still_applies_to_a_press(self, monkeypatch):
        card = _late(monkeypatch, hard_days=30)
        _plugin, _ctx, ease = _enabled(force_again_after_days=7)

        assert ease.compute_ease(card, 3) == 1

    def test_force_again_is_off_by_default(self, monkeypatch):
        card = _late(monkeypatch, hard_days=30)
        _plugin, _ctx, ease = _enabled()

        assert OverdueGuardSettings().force_again_after_days == 0
        assert ease.compute_ease(card, 3) == 2

    def test_a_card_on_time_keeps_any_grade(self, monkeypatch):
        card = _late(monkeypatch, late=0)
        _plugin, _ctx, ease = _enabled(measured=MeasuredEase(3, 0.5, CHOICE))

        assert ease.compute_ease(card, 3) == 3


class TestTheAnswerIsExpected:
    """A real answer tells the rescheduler which late card is answered, and from what interval."""

    def test_a_real_answer_of_a_late_card_is_noted(self, monkeypatch):
        card = _late(monkeypatch)
        plugin, _ctx, ease = _enabled()

        ease.compute_ease(card, 3)

        assert plugin._rescheduler._expected[:2] == (1, 10.0)

    def test_a_preview_notes_nothing(self, monkeypatch):
        card = _late(monkeypatch)
        plugin, _ctx, ease = _enabled()

        ease.compute_ease(card, 3, apply=False)

        assert plugin._rescheduler._expected is None

    def test_an_answer_on_time_clears_an_earlier_note(self, monkeypatch):
        card = _late(monkeypatch)
        plugin, _ctx, ease = _enabled()
        ease.compute_ease(card, 3)
        monkeypatch.setattr("time.time", lambda: 10 * _DAY)  # due today: on time

        ease.compute_ease(card, 3)

        assert plugin._rescheduler._expected is None

    def test_enabling_listens_for_answers_and_disabling_stops(self, gui_hooks):
        plugin, ctx, _ease = _enabled()
        assert gui_hooks.reviewer_did_answer_card.count() == 1

        plugin.on_disable(ctx)

        assert gui_hooks.reviewer_did_answer_card.count() == 0
        assert plugin._rescheduler is None


class TestTheDescriberSaysTheCap:
    def test_a_late_hard_says_how_long_it_will_really_wait(self, monkeypatch):
        card = _late(monkeypatch, hard_days=30)
        _plugin, _ctx, ease = _enabled()

        [status] = ease.describe_all(card)

        assert status.state == "Hard: 30 days → 12 days"
        assert status.intervals_by_ease() == {2: 12 * _DAY}
        assert status.reason == (
            "12 days late on a 10-day interval: a grade nothing measured is lowered to "
            "Hard, and Hard waits 12 days instead of 30 days."
        )

    def test_an_untrusted_measurement_says_its_source(self, monkeypatch):
        card = _late(monkeypatch, hard_days=30)
        _plugin, _ctx, ease = _enabled(measured=MeasuredEase(3, 1.0, CHOICE))

        status = ease.describe_all(card)[-1]

        assert status.state == "Hard: 30 days → 12 days"
        assert (
            "a choice or quiz is not a trusted answer: Good is lowered to Hard"
            in status.reason
        )

    def test_a_trusted_measurement_is_kept_and_not_acted_on(self, monkeypatch):
        card = _late(monkeypatch, hard_days=30)
        _plugin, _ctx, ease = _enabled(measured=MeasuredEase(3, 0.8, TYPED))

        status = ease.describe_all(card)[-1]

        assert status.applies is False
        assert status.state == "keeps measured Good"
        assert "measured off a typed answer, a trusted answer" in status.reason
        # Still says what a Hard would wait: another button may give Hard.
        assert status.intervals_by_ease() == {2: 12 * _DAY}

    def test_no_cap_is_said_when_anki_already_schedules_within_it(self, monkeypatch):
        card = _late(monkeypatch, hard_days=11)
        _plugin, _ctx, ease = _enabled()

        [status] = ease.describe_all(card)

        assert status.state == "overdue → Hard"
        assert status.intervals == ()


class TestPerNoteType:
    """A note type's own rule and cap weigh its cards (ADR-090)."""

    @staticmethod
    def _enabled(values: dict):
        from omnia.core.components.config.note_types import OVERRIDES_KEY

        section = {OVERRIDES_KEY: {"42": {"name": "Verbs", "values": values}}}
        ease = EasePipeline()
        ctx = types.SimpleNamespace(
            plugin_id="overdue_guard",
            settings=OverdueGuardSettings(),
            ease=ease,
            config=types.SimpleNamespace(raw_section=lambda _id: section),
        )
        plugin = OverdueGuardPlugin()
        plugin.on_enable(ctx)
        return plugin, ease

    @staticmethod
    def _on(card, note_type_id: int):
        card.note_type = lambda: {"id": note_type_id}
        return card

    def test_the_rule_follows_the_note_type(self, monkeypatch):
        card = _late(monkeypatch)  # 12 days late on a 10-day interval: 1.2×
        _plugin, ease = self._enabled({"ratio": 2.0})

        assert ease.compute_ease(self._on(card, 42), 3) == 3  # under its 2.0×
        assert ease.compute_ease(self._on(card, 7), 3) == 2  # over the feature's 0.8×

    def test_a_cards_own_rule_wins_over_its_note_types(self, monkeypatch):
        from omnia.core.components.config.note_types import OVERRIDES_KEY

        card = _late(monkeypatch)  # 1.2× late
        section = {
            OVERRIDES_KEY: {
                "42": {
                    "name": "Verbs",
                    "values": {"ratio": 2.0},
                    "cards": {"Reverse": {"values": {"ratio": 1.0}}},
                }
            }
        }
        ease = EasePipeline()
        ctx = types.SimpleNamespace(
            plugin_id="overdue_guard",
            settings=OverdueGuardSettings(),
            ease=ease,
            config=types.SimpleNamespace(raw_section=lambda _id: section),
        )
        OverdueGuardPlugin().on_enable(ctx)
        card = self._on(card, 42)
        card.template = lambda: {"name": "Reverse"}
        assert ease.compute_ease(card, 3) == 2  # over the card's 1.0×
        card.template = lambda: {"name": "Card 1"}
        assert ease.compute_ease(card, 3) == 3  # under the note type's 2.0×

    def test_the_cap_handed_to_the_rescheduler_follows_the_note_type(self, monkeypatch):
        card = _late(monkeypatch)
        plugin, ease = self._enabled({"hard_cap_factor": 2.0})

        ease.compute_ease(self._on(card, 42), 3)
        assert plugin._rescheduler._expected[2].limit(10) == 20
        ease.compute_ease(self._on(card, 7), 3)
        assert plugin._rescheduler._expected[2].limit(10) == 12


class TestTrustedAnswersSettings:
    """ADR-094: three ticks per note type replace the trust mark."""

    def test_typed_and_spoken_are_trusted_by_default_choices_are_not(self):
        assert OverdueGuardSettings().trusted_sources() == frozenset({TYPED, SPOKEN})

    def test_the_ticks_say_the_trusted_sources(self):
        settings = OverdueGuardSettings(
            trust_typed=False, trust_spoken=False, trust_choice=True
        )

        assert settings.trusted_sources() == frozenset({CHOICE})

    def test_the_retired_trust_mark_is_dropped_on_load(self):
        loaded = OverdueGuardSettings.parse_obj({"trust_measured_from": 0.85})

        assert "trust_measured_from" not in loaded.dict()

    def test_every_tick_is_per_note_type(self):
        from omnia.core.components.config.note_types import NoteTypeSettings

        keys = NoteTypeSettings.overridable_keys(OverdueGuardSettings)
        assert {"trust_typed", "trust_spoken", "trust_choice"} <= keys


class TestSwitchedOff:
    """A note type or card switched off is never capped; its rule is kept."""

    @staticmethod
    def _enabled(overrides: dict):
        from omnia.core.components.config.note_types import OVERRIDES_KEY

        section = {OVERRIDES_KEY: overrides}
        ease = EasePipeline()
        ctx = types.SimpleNamespace(
            plugin_id="overdue_guard",
            settings=OverdueGuardSettings(),
            ease=ease,
            config=types.SimpleNamespace(raw_section=lambda _id: section),
        )
        plugin = OverdueGuardPlugin()
        plugin.on_enable(ctx)
        return plugin, ease

    _OFF = {"42": {"name": "Verbs", "values": {"ratio": 0.5}, "enabled": False}}
    _on = staticmethod(TestPerNoteType._on)

    def test_a_late_card_there_keeps_its_grade_and_notes_no_cap(self, monkeypatch):
        card = _late(monkeypatch)  # 1.2× late: over the feature's 0.8×
        plugin, ease = self._enabled(self._OFF)
        ease.compute_ease(self._on(card, 7), 3)  # an on card noted first
        assert plugin._rescheduler._expected is not None

        assert ease.compute_ease(self._on(card, 42), 3) == 3
        assert plugin._rescheduler._expected is None

    def test_another_note_type_is_capped_as_before(self, monkeypatch):
        card = _late(monkeypatch)
        plugin, ease = self._enabled(self._OFF)

        assert ease.compute_ease(self._on(card, 7), 3) == 2
        assert plugin._rescheduler._expected[:2] == (1, 10.0)

    def test_switched_on_again_its_kept_rule_applies(self, monkeypatch):
        card = _late(monkeypatch, late=6.0)  # 0.6× late: under the feature's 0.8×
        kept = {k: v for k, v in self._OFF["42"].items() if k != "enabled"}
        _plugin, ease = self._enabled({"42": kept})

        assert ease.compute_ease(self._on(card, 42), 3) == 2  # over its kept 0.5×
        assert ease.compute_ease(self._on(card, 7), 3) == 3

    def test_its_status_is_off_here(self, monkeypatch):
        card = _late(monkeypatch)
        _plugin, ease = self._enabled(self._OFF)

        [status] = ease.describe_all(self._on(card, 42))
        assert (status.applies, status.state, status.label) == (
            False,
            "off here",
            "Overdue",
        )
        assert ease.describe_all(self._on(card, 7))[0].state != "off here"

    def test_a_card_switched_off_under_an_on_note_type(self, monkeypatch):
        overrides = {
            "42": {
                "name": "Verbs",
                "values": {},
                "cards": {"Reverse": {"values": {}, "enabled": False}},
            }
        }
        card = self._on(_late(monkeypatch), 42)
        _plugin, ease = self._enabled(overrides)

        card.template = lambda: {"name": "Reverse"}
        assert ease.compute_ease(card, 3) == 3
        card.template = lambda: {"name": "Card 1"}
        assert ease.compute_ease(card, 3) == 2
