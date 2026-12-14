"""Tests for the review chain (:class:`ReviewChain`)."""

from __future__ import annotations

from review_gate.chain import ReviewChain
from review_gate.findings.finding import Finding
from review_gate.verdict.outcome import APPROVE, BLOCKING, DEFERRED, Outcome


def reviewers(coderabbit: Outcome | None = None):
    found = ReviewChain.builtin()
    found["coderabbit"] = lambda: coderabbit or Outcome.fall_through("timed out")
    return found


class TestTheChain:
    def test_the_default_is_the_hosted_bots_then_the_models_then_off(self):
        assert ReviewChain("").entries == [
            "cubic",
            "coderabbit",
            "openrouter",
            "groq",
            "gemini",
            "off",
        ]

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

    def test_unknown_and_empty_entries_fall_through(self):
        result = ReviewChain("nonsense,,unknown,off").run(reviewers())
        assert (result.verdict, result.source) == (APPROVE, "off")
        assert len(result.trail) == 4

    def test_claude_defers_to_the_claude_jobs(self):
        result = ReviewChain("claude,off").run(reviewers())
        assert (result.verdict, result.source) == (DEFERRED, "claude")

    def test_nothing_deciding_is_blocking(self):
        result = ReviewChain("coderabbit,nonsense").run(reviewers())
        assert (result.verdict, result.source) == (BLOCKING, "none")


class TestWholeEntries:
    def test_only_a_whole_entry_names_claude(self):
        assert ReviewChain(" Claude ,off").names("claude")
        assert not ReviewChain("not-claude,off").names("claude")


class TestTheRelay:
    """A model entry that left files hands them to the next model entries."""

    RELAY = ("gemini", "groq")

    def test_files_left_go_to_the_next_relay_entry_and_decisions_merge(self):
        major = Finding("Major", "Leak.", "https://example.com/c/1")
        found = reviewers()
        found["gemini"] = lambda: Outcome(
            BLOCKING, "1 Major", (major,), left=("b.py",), coverage="1 of 2"
        )
        found["groq"] = lambda: Outcome(APPROVE, "clean", coverage="2 of 2")
        result = ReviewChain("gemini,groq,coderabbit,off").run(found, self.RELAY)
        assert (result.verdict, result.source) == (BLOCKING, "gemini+groq")
        assert result.outcome.findings == (major,)
        assert result.outcome.coverage == "2 of 2" and not result.partial
        assert [entry for entry, _ in result.trail] == ["gemini", "groq"]

    def test_a_falling_through_relay_entry_keeps_the_partial_decision(self):
        found = reviewers(coderabbit=Outcome(BLOCKING, "never asked"))
        found["gemini"] = lambda: Outcome(APPROVE, "half", left=("b.py",))
        found["groq"] = lambda: Outcome.fall_through("429")
        result = ReviewChain("gemini,groq,coderabbit,off").run(found, self.RELAY)
        assert (result.verdict, result.source) == (APPROVE, "gemini")
        assert result.partial and result.outcome.left == ("b.py",)
        assert [entry for entry, _ in result.trail] == ["gemini", "groq"]

    def test_the_handoff_never_reaches_an_entry_outside_the_relay(self):
        found = reviewers(coderabbit=Outcome(BLOCKING, "never asked"))
        found["gemini"] = lambda: Outcome(APPROVE, "half", left=("b.py",))
        result = ReviewChain("gemini,coderabbit,off").run(found, self.RELAY)
        assert (result.verdict, result.source) == (APPROVE, "gemini")
        assert result.partial

    def test_without_a_relay_the_first_decision_stands(self):
        found = reviewers()
        found["gemini"] = lambda: Outcome(APPROVE, "half", left=("b.py",))
        result = ReviewChain("gemini,coderabbit").run(found)
        assert result.source == "gemini" and len(result.trail) == 1
