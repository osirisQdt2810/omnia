"""Tests for the review chain (:class:`ReviewChain`)."""

from __future__ import annotations

from scripts.ci.review_gate.chain import ReviewChain
from scripts.ci.review_gate.outcome import APPROVE, BLOCKING, DEFERRED, Outcome


def reviewers(claude: bool = False, coderabbit: Outcome | None = None):
    found = ReviewChain.builtin(claude)
    found["coderabbit"] = lambda: coderabbit or Outcome.fall_through("timed out")
    return found


class TestTheChain:
    def test_the_default_is_coderabbit_then_off(self):
        assert ReviewChain("").entries == ["coderabbit", "off"]

    def test_entries_are_trimmed_and_lowercased(self):
        assert ReviewChain(" CodeRabbit , off").entries == ["coderabbit", "off"]

    def test_coderabbit_decides_when_it_answers(self):
        result = ReviewChain("coderabbit,off").run(
            reviewers(coderabbit=Outcome(BLOCKING, "1 Major"))
        )
        assert (result.verdict, result.source) == (BLOCKING, "coderabbit")

    def test_a_coderabbit_fall_through_reaches_off(self):
        result = ReviewChain("coderabbit,off").run(reviewers())
        assert (result.verdict, result.source) == (APPROVE, "off")
        assert [entry for entry, _ in result.trail] == ["coderabbit", "off"]

    def test_gemini_unknown_and_empty_entries_fall_through(self):
        result = ReviewChain("gemini,,nonsense,off").run(reviewers())
        assert (result.verdict, result.source) == (APPROVE, "off")
        assert len(result.trail) == 4

    def test_claude_defers_to_the_claude_jobs(self):
        result = ReviewChain("claude,off").run(reviewers(claude=True))
        assert (result.verdict, result.source) == (DEFERRED, "claude")

    def test_claude_falls_through_when_claude_review_is_off(self):
        result = ReviewChain("claude,off").run(reviewers(claude=False))
        assert result.source == "off"

    def test_nothing_deciding_is_blocking(self):
        result = ReviewChain("coderabbit,gemini").run(reviewers())
        assert (result.verdict, result.source) == (BLOCKING, "none")
