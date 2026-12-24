"""Secure bars as Anki searches, and shares rounded up in cards."""

from __future__ import annotations

import pytest

from omnia.plugins.samples.sample.shared_features.study_path.rules import (
    PathThresholds,
    SecureBar,
)


class TestSecureBar:
    def test_with_fsrs_stability_and_recall(self):
        assert SecureBar(3.0, 0.85).search("mid:1 OR mid:2", fsrs=True) == (
            "(mid:1 OR mid:2) prop:s>=3 prop:r>=0.85"
        )

    def test_without_fsrs_the_interval_ceiled(self):
        assert SecureBar(2.5, 0.85).search("mid:1", fsrs=False) == "(mid:1) prop:ivl>=3"


class TestShares:
    @pytest.mark.parametrize(
        ("total", "needed"), [(20, 18), (21, 19), (10, 9), (1, 1), (0, 0)]
    )
    def test_needed_rounds_up_in_cards(self, total, needed):
        assert PathThresholds.needed(total, 0.9) == needed

    def test_met_exactly_at_the_share(self):
        assert PathThresholds.met(18, 20, 0.9)
        assert not PathThresholds.met(17, 20, 0.9)

    def test_nothing_to_count_is_never_met(self):
        assert not PathThresholds.met(0, 0, 0.9)

    def test_deficit_counts_the_cards_still_to_secure(self):
        assert PathThresholds.deficit(15, 20, 0.9) == 3
        assert PathThresholds.deficit(20, 20, 0.9) == 0
