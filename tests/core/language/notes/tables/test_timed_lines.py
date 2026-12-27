"""A timed line as a row of a field, there and back (pure)."""

from __future__ import annotations

import pytest

from omnia.core.language.notes.tables import FieldRows, TimedLine, clock


class TestClock:
    @pytest.mark.parametrize(
        ("seconds", "shown"),
        [(0, "0:00.0"), (59.96, "1:00.0"), (83.45, "1:23.4"), (3661, "1:01:01.0")],
    )
    def test_tenths(self, seconds, shown):
        assert clock(seconds) == shown

    def test_whole_seconds(self):
        assert clock(83.9, tenths=False) == "1:23"


class TestTheRow:
    @pytest.mark.parametrize(
        "line",
        [TimedLine(1, 2.5, "Tom & I", "Tom và tôi"), TimedLine(3700, 3701, "Go")],
    )
    def test_a_line_reads_back(self, line):
        assert TimedLine.read(FieldRows.write([line.row])) == [line]

    def test_a_row_that_does_not_read_is_left_out(self):
        field = "0:01 – 0:02 | a |<div>broken</div><div>0:03 - 0:04 | |</div>"

        assert TimedLine.read(field) == [TimedLine(1, 2, "a")]
