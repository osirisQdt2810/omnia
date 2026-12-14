"""Tests for Cubic's P-levels and confidence as severities (:class:`CubicLevel`)."""

from __future__ import annotations

from review_gate.sources.hosted.cubic.levels import CubicLevel

from tests.scripts.ci.review_gate.sources.hosted.cubic.fakes import cubic_comment


class TestCubicLevel:
    def test_p_levels_map_onto_the_gates_severities(self):
        assert [CubicLevel.severity(f"P{n}") for n in range(4)] == [
            "Critical",
            "Major",
            "Minor",
            "Trivial",
        ]

    def test_a_low_confidence_blocker_counts_as_minor(self):
        assert CubicLevel.severity("P1", 4) == "Minor"
        assert CubicLevel.severity("P1", 5) == "Major"
        assert CubicLevel.severity("P3", 2) == "Trivial"

    def test_the_level_text_and_confidence_are_read(self):
        body = cubic_comment("P2: The cache never expires. Add a TTL.", confidence=7)
        assert CubicLevel.read(body) == ("P2", "The cache never expires. Add a TTL.")
        assert CubicLevel.confidence(body) == 7
        assert CubicLevel.title("The cache never expires. Add a TTL.") == (
            "The cache never expires."
        )

    def test_only_a_real_one_to_ten_confidence_counts(self):
        for raw in ("0", "-3", "true", "11", '"9"'):
            body = f'<!-- metadata:{{"confidence":{raw}}} -->\nP1: x'
            assert CubicLevel.confidence(body) is None, raw
            assert CubicLevel.severity("P1", CubicLevel.confidence(body)) == "Major"
