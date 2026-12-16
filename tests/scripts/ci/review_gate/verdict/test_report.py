"""Tests for the gate's Markdown (:class:`GateReport`)."""

from __future__ import annotations

from review_gate.chain import ReviewChain
from review_gate.findings.finding import Finding
from review_gate.verdict.outcome import APPROVE, BLOCKING, Outcome
from review_gate.verdict.report import GateReport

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


class TestSourceLine:
    def test_it_names_every_source_that_contributed_findings(self) -> None:
        chain = ReviewChain("cubic,coderabbit,openrouter,groq,gemini,off")
        outcome = Outcome(APPROVE, "none open", sources=("openrouter", "groq"))
        result = chain.run({"openrouter": lambda: outcome})
        assert result.source == "openrouter"  # the output Auto-merge reads is unchanged
        text = GateReport(result, HEAD, chain.entries).markdown()
        assert "**Source:** `openrouter+groq`" in text

    def test_relayed_entries_and_finding_sources_merge_once(self) -> None:
        first = Outcome(APPROVE, "a", sources=("gemini",), left=("b.py",))
        later = Outcome(APPROVE, "b", sources=("groq", "gemini"))
        chain = ReviewChain("gemini,groq,off")
        result = chain.run(
            {"gemini": lambda: first, "groq": lambda: later}, ("gemini", "groq")
        )
        text = GateReport(result, HEAD, chain.entries).markdown()
        assert "**Source:** `gemini+groq`" in text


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
            "None of these was raised on this head: they come from earlier reviews and"
            " still block."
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


class TestCoverage:
    def report(self, left: tuple[str, ...]) -> str:
        coverage = "Reviewed 2 of 4 files (by gemini: 1, groq: 1)"
        chain = ReviewChain("gemini,off")
        result = chain.run(
            {
                "gemini": lambda: Outcome(
                    APPROVE, "reviewed", left=left, coverage=coverage
                )
            }
        )
        return GateReport(result, HEAD, chain.entries).markdown()

    def test_the_coverage_line_names_each_source(self) -> None:
        text = self.report(())
        assert (
            "\n**Coverage:** Reviewed 2 of 4 files (by gemini: 1, groq: 1).\n" in text
        )
        assert "**Verdict:** APPROVE ·" in text and "Not reviewed" not in text

    def test_files_left_make_a_partial_approve_that_lists_them(self) -> None:
        text = self.report(("c.py", "d.py"))
        assert "**Verdict:** APPROVE (partial review) ·" in text
        assert "### Not reviewed (2 file(s))" in text
        assert "\n- `c.py`\n- `d.py`\n" in text

    def test_a_long_list_is_cut(self) -> None:
        text = self.report(tuple(f"f{n}.py" for n in range(GateReport.LISTED + 3)))
        assert "- … and 3 more" in text

    def test_a_blocking_verdict_is_never_called_partial(self) -> None:
        chain = ReviewChain("gemini,off")
        result = chain.run(
            {"gemini": lambda: Outcome(BLOCKING, "1 Major", left=("c.py",))}
        )
        text = GateReport(result, HEAD, chain.entries).markdown()
        assert "**Verdict:** BLOCKING ·" in text and "### Not reviewed" in text


class TestPrecisionFooter:
    def test_the_footer_shows_how_each_source_fared(self) -> None:
        chain = ReviewChain("openrouter,off")
        outcome = Outcome(APPROVE, "ok", precision="openrouter: 2 unverifiable")
        result = chain.run({"openrouter": lambda: outcome})
        text = GateReport(result, HEAD, chain.entries).markdown()
        assert "**Precision (this PR):** openrouter: 2 unverifiable." in text


class TestFindingLinks:
    def test_a_title_cannot_close_its_link_label_early(self):
        finding = Finding("Minor", "x](https://bad.example)", "https://example.com/c/3")
        assert finding.render() == (
            "- **Minor**: [x\\](https://bad.example)](https://example.com/c/3)"
        )
