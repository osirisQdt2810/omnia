"""The edit likeness both sound algorithms and the spelling score by (pure)."""

from __future__ import annotations

import pytest

from omnia.plugins.reviewing.voice_answer.matching.sounds import levenshtein_ratio


class TestLevenshteinRatio:
    @pytest.mark.parametrize(
        ("a", "b", "ratio"),
        [
            ("cat", "cat", 1.0),
            ("cat", "cut", 2 / 3),
            ("", "", 1.0),
            ("abc", "", 0.0),
            ("kitten", "sitting", 1 - 3 / 7),
        ],
    )
    def test_ratio(self, a, b, ratio):
        assert levenshtein_ratio(a, b) == pytest.approx(ratio)
