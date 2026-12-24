"""Two words compared by their Double Metaphone codes (pure)."""

from __future__ import annotations

import pytest

from omnia.plugins.reviewing.voice_answer.matching.sounds import MetaphoneLikeness


class TestMetaphoneLikeness:
    @pytest.mark.parametrize(
        ("expected", "heard", "likeness"),
        [
            (("ensue",), ("in", "so"), 1.0),  # ANS, ANS
            (("allege",), ("elegy",), 1.0),
            (("fill",), ("fell",), 1.0),  # vowels are not in a code
            (("pounce",), ("pounds",), 3 / 4),  # PNS, PNTS
        ],
    )
    def test_the_likeness_of_the_codes(self, expected, heard, likeness):
        assert MetaphoneLikeness().likeness(expected, heard) == pytest.approx(likeness)
