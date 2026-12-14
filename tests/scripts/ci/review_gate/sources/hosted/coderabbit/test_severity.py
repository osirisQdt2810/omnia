"""Tests for CodeRabbit's blocking severity labels (:class:`SeverityLabel`)."""

from __future__ import annotations

import pytest
from review_gate.sources.hosted.coderabbit.severity import SeverityLabel

BADGE = '**<picture><img src="https://example.com/{0}-16.svg" alt=""></picture> {1}** · **Q**'


class TestSeverityLabel:
    @pytest.mark.parametrize(
        "opening, severity",
        [
            (BADGE.format("major", "Major"), "Major"),
            (BADGE.format("critical", "Critical"), "Critical"),
            (BADGE.format("amber", "Minor"), ""),  # recognised, never blocking
            ("_⚠️ Potential issue_ | _🟠 Major_", "Major"),
            ("_⚠️ Potential issue_ | _🔴 Critical_", "Critical"),
            ("** Major**", "Major"),
        ],
    )
    def test_blocking_labels_are_found(self, opening, severity):
        assert (
            SeverityLabel.blocking(f"<!-- generated -->\n\n{opening}\n\n**Title**")
            == severity
        )

    @pytest.mark.parametrize(
        "opening",
        [
            BADGE.format("neutral", "Trivial"),
            "_🧹 Nitpick_ | _🔵 Trivial_",
            "**Minor: a bold title, not a label.**",
        ],
    )
    def test_other_labels_and_titles_do_not_block(self, opening):
        assert SeverityLabel.blocking(opening) == ""

    @pytest.mark.parametrize(
        "opening, label",
        [
            (BADGE.format("amber", "Minor"), "Minor"),
            (BADGE.format("neutral", "Trivial"), "Trivial"),
            ("_🧹 Nitpick_ | _🔵 Trivial_", "Nitpick"),
            ("_⚠️ Potential issue_ | _🟠 Major_", "Major"),
            ("**Minor: a bold title, not a label.**", ""),
        ],
    )
    def test_every_label_is_read(self, opening, label):
        assert SeverityLabel.label(f"{opening}\n\n**Title**") == label

    def test_only_the_opening_lines_count(self):
        prose = "a\nb\nc\n_🟠 Major_ appears in the prose only"
        assert SeverityLabel.blocking(prose) == ""
