"""A part answered on the page, as reported and checked (:class:`PartReport`)."""

from __future__ import annotations

import pytest

from omnia.plugins.samples.sample.interview_speaking.step_through.flow import (
    PartReport,
)


class TestPartReport:
    def test_a_said_part_with_its_latency(self):
        report = PartReport.parse(
            {
                "card_id": "7",
                "k": 1,
                "kind": "said",
                "text": " the cache ",
                "latency_s": 1.5,
            }
        )

        assert report == PartReport(7, 1, "said", "the cache", -1, 1.5)

    def test_a_pick(self):
        report = PartReport.parse({"card_id": 7, "k": 0, "kind": "choice", "option": 2})

        assert (report.kind, report.option) == ("choice", 2)

    @pytest.mark.parametrize(
        "data",
        [
            {"k": 0, "kind": "said"},
            {"card_id": 7, "k": -1, "kind": "said"},
            {"card_id": 7, "k": 0, "kind": "shout"},
            {"card_id": 7, "k": 0, "kind": "said", "text": 5},
            {"card_id": 7, "k": 0, "kind": "said", "text": "x" * 5001},
            {"card_id": 7, "k": 0, "kind": "said", "latency_s": -2},
            {"card_id": 7, "k": "one", "kind": "said"},
        ],
    )
    def test_anything_else_is_refused(self, data):
        assert PartReport.parse(data) is None
