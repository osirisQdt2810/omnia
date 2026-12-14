"""Tests for the shared PR review's one verdict (:class:`GateVerdict`)."""

from __future__ import annotations

import pytest
from review_gate.verdict.gate import GateVerdict


class TestGateVerdict:
    @pytest.mark.parametrize(
        "body, gate, source, claude, expected",
        [
            ("success", "APPROVE", "coderabbit", "", ("APPROVE", "coderabbit")),
            ("success", "APPROVE", "off", "", ("APPROVE", "off")),
            ("failure", "APPROVE", "coderabbit", "", ("BLOCKING", "pr-body")),
            ("success", "BLOCKING", "coderabbit", "", ("BLOCKING", "coderabbit")),
            ("success", "DEFERRED", "claude", "APPROVE", ("APPROVE", "claude")),
            ("success", "DEFERRED", "claude", "BLOCKING", ("BLOCKING", "claude")),
            ("success", "", "", "", ("BLOCKING", "none")),
        ],
    )
    def test_the_verdict(self, body, gate, source, claude, expected):
        assert GateVerdict(body, gate, source, claude).decide() == expected
