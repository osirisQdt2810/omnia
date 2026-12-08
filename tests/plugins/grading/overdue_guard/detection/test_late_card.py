"""How late a card is, read from Anki (``detection/late_card.py``)."""

from __future__ import annotations

import types

import pytest

from omnia.core.system import anki_compat
from omnia.plugins.grading.overdue_guard.detection.late_card import LateCard

_DAY = 86_400


@pytest.fixture
def reviewed_22_days_ago(monkeypatch):
    """An Anki whose cards were last reviewed 22 days before now."""
    monkeypatch.setattr(anki_compat, "card_last_review_ms", lambda card: 0)
    monkeypatch.setattr("time.time", lambda: 22 * _DAY)


class TestRead:
    def test_late_days_are_the_days_past_due(self, reviewed_22_days_ago):
        late = LateCard.read(types.SimpleNamespace(ivl=10))
        assert late is not None
        assert late.ivl_days == 10.0
        assert late.late_days == pytest.approx(12.0)

    def test_a_card_never_reviewed_has_no_timing(self, monkeypatch):
        monkeypatch.setattr(anki_compat, "card_last_review_ms", lambda card: None)
        assert LateCard.read(types.SimpleNamespace(ivl=10)) is None

    def test_a_card_without_an_interval_counts_every_day_as_late(
        self, reviewed_22_days_ago
    ):
        late = LateCard.read(types.SimpleNamespace())
        assert late is not None
        assert late.ivl_days == 0.0
        assert late.late_days == pytest.approx(22.0)


class TestHardDays:
    def test_it_is_anki_s_hard_interval_in_days(self, monkeypatch):
        asked: list[int] = []

        def next_interval(card, ease):
            asked.append(ease)
            return 3 * _DAY

        monkeypatch.setattr(anki_compat, "next_interval_seconds", next_interval)
        assert LateCard(object(), 10.0, 12.0).hard_days() == 3.0
        assert asked == [2]

    def test_no_interval_from_anki_is_zero_days(self, monkeypatch):
        monkeypatch.setattr(
            anki_compat, "next_interval_seconds", lambda card, ease: None
        )
        assert LateCard(object(), 10.0, 12.0).hard_days() == 0.0
