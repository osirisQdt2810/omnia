"""Tests for the files the model entries reviewed, shared by them (:class:`ReviewCoverage`)."""

from __future__ import annotations

from review_gate.sources.models.coverage import ReviewCoverage


def started() -> ReviewCoverage:
    coverage = ReviewCoverage()
    coverage.start(["a.py", "b.py", "c.py"], [("uv.lock", "lock file")], "")
    return coverage


class TestCoverage:
    def test_nothing_is_said_before_an_entry_read_the_pr(self):
        coverage = ReviewCoverage()
        assert not coverage.started and coverage.line() == ""
        assert coverage.remaining == ()

    def test_what_each_source_reviewed_leaves_the_rest_in_pr_order(self):
        coverage = started()
        coverage.record("gemini", ["b.py", "not-in-the-pr.py"])
        assert coverage.remaining == ("a.py", "c.py")
        coverage.record("groq", ["c.py", "a.py"])
        assert coverage.remaining == () and coverage.reviewed == (
            "a.py",
            "b.py",
            "c.py",
        )

    def test_the_line_names_every_source_in_review_order(self):
        coverage = started()
        coverage.record("gemini", ["a.py"])
        coverage.record("groq", ["b.py"])
        assert coverage.line() == "Reviewed 2 of 3 files (by gemini: 1, groq: 1)"

    def test_a_continued_review_says_so(self):
        coverage = ReviewCoverage()
        coverage.start(["a.py"], [], "b" * 40)
        assert coverage.line() == (
            "Reviewed 0 of 1 files, changed since `bbbbbbb` or left unreviewed there"
        )

    def test_an_earlier_review_is_absorbed_once(self):
        coverage = started()
        coverage.record("gemini", ["a.py"])
        coverage.absorb("gemini", ["a.py", "b.py", "c.py"])
        assert coverage.remaining == ("b.py", "c.py")

    def test_an_earlier_review_without_a_file_list_covered_everything(self):
        coverage = started()
        coverage.absorb("groq", None)
        assert coverage.remaining == ()
