"""Tests for the gate's Markdown (:class:`GateReport`)."""

from __future__ import annotations

from scripts.ci.review_gate.chain import ReviewChain
from scripts.ci.review_gate.outcome import BLOCKING, Finding, Outcome
from scripts.ci.review_gate.report import GateReport

HEAD = "4f2c9a1e8b7d6c5f4e3d2c1b0a9f8e7d6c5b4a39"


class TestGateReport:
    def test_it_names_the_verdict_source_findings_and_trail(self) -> None:
        finding = Finding(
            "Major", "Unbounded retry.", "https://example.com/c/1", "a.py:3"
        )
        chain = ReviewChain("coderabbit,off")
        result = chain.run(
            {"coderabbit": lambda: Outcome(BLOCKING, "1 Major", (finding,))}
        )
        text = GateReport(result, HEAD, chain.entries).markdown()
        assert text.startswith("## Review gate\n")
        assert (
            "**Verdict:** BLOCKING · **Source:** `coderabbit` · head `4f2c9a1`" in text
        )
        assert (
            "- **Major** `a.py:3`: [Unbounded retry.](https://example.com/c/1)" in text
        )
        assert "- `coderabbit`: BLOCKING (1 Major)" in text
