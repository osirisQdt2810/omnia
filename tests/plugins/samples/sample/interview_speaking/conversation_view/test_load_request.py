"""Tests for ``spec.LoadRequest``: the panel's ``load`` message, validated."""

from __future__ import annotations

import pytest

from omnia.plugins.samples.sample.interview_speaking.conversation_view.spec import (
    LoadRequest,
)


class TestLoadRequest:
    @pytest.mark.parametrize(
        "args,expected",
        [
            (["12", "answer"], (12, "answer")),
            (["12"], (12, "question")),
            (["12", "elsewhere"], (12, "question")),
        ],
    )
    def test_reads_the_note_and_side(self, args, expected):
        request = LoadRequest.parse({"args": args})
        assert request is not None
        assert (request.note_id, request.side) == expected

    @pytest.mark.parametrize(
        "data", [{}, {"args": []}, {"args": ["-1"]}, {"args": ["x"]}, {"args": [3]}]
    )
    def test_refuses_a_malformed_message(self, data):
        assert LoadRequest.parse(data) is None
