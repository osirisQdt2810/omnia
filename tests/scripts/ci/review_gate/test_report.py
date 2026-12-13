"""Tests for the gate's Markdown (:class:`GateReport`)."""

from __future__ import annotations

from review_gate.chain import ReviewChain
from review_gate.outcome import APPROVE, BLOCKING, Finding, Outcome
from review_gate.report import GateReport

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


class TestFindingOrigins:
    def report(self, commit: str) -> str:
        finding = Finding("Major", "Leak.", "https://example.com/c/2", "b.py:9", commit)
        chain = ReviewChain("coderabbit,off")
        result = chain.run(
            {"coderabbit": lambda: Outcome(BLOCKING, "1 open", (finding,))}
        )
        return GateReport(result, HEAD, chain.entries).markdown()

    def test_each_finding_names_the_review_that_raised_it(self) -> None:
        text = self.report("0a1b2c3")
        assert "— from CodeRabbit's review of `0a1b2c3`, still unresolved" in text

    def test_older_findings_only_are_announced(self) -> None:
        note = (
            "None of these was raised on this head: they come from earlier reviews and are"
            " still open."
        )
        assert note in self.report("0a1b2c3")
        assert note not in self.report(HEAD[:7])


class TestNotes:
    def test_non_blocking_body_findings_are_listed_apart(self) -> None:
        note = Finding(
            "Outside diff (no severity)",
            "Bind Enter.",
            "https://example.com/r/9",
            "p.py:3",
        )
        chain = ReviewChain("coderabbit,off")
        result = chain.run(
            {"coderabbit": lambda: Outcome(APPROVE, "reviewed", notes=(note,))}
        )
        text = GateReport(result, HEAD, chain.entries).markdown()
        assert "### Critical / Major findings" not in text
        assert "### Not blocking: listed in CodeRabbit's review body" in text
        assert (
            "- **Outside diff (no severity)** `p.py:3`: [Bind Enter.](https://example.com/r/9)"
            in text
        )


class TestTheOpenFindingsLine:
    def test_an_approve_says_what_is_still_open(self) -> None:
        summary = (
            "0 Critical/Major open; non-blocking open: 3 Minor, 1 Trivial (logged to Tech"
            " debt)"
        )
        chain = ReviewChain("coderabbit,off")
        result = chain.run(
            {"coderabbit": lambda: Outcome(APPROVE, "reviewed", summary=summary)}
        )
        text = GateReport(result, HEAD, chain.entries).markdown()
        assert f"\n**Open findings:** {summary}.\n" in text
